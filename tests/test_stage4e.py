"""Tests of the local tool boundary and scripted Purdue transport."""

from dataclasses import asdict
import json
import unittest
from unittest.mock import patch
from pathlib import Path

from streamlit.testing.v1 import AppTest

from src import ai_review as ai
from src.financial_tools import run_financial_tool
from src.workspace import calculate_case


def make_tool(case, name, args=None):
    return {"case_version": case.version, "tool": name, "arguments": args or {}}


def response(case, action="challenge_assumptions", adjustment=None):
    return {
        "case_version": case.version, "research_action": action, "claim": "The price exceeds the base value.",
        "concern": "Under the stated valuation policy the price relationship limits eligibility.",
        "evidence_ids": ["BRIDGE", "FORECAST", "NETFLIX-CONTENT"], "driver": "structural_wacc" if adjustment else "wacc",
        "verification_step": "Confirm the assumptions used for the comparison.", "adjustment": adjustment,
        "decision_implication": "The active financial case clears no position.",
        "limitations": "The setup uses historical market evidence and analyst assumptions.",
    }


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.case = calculate_case()

    def test_read_only_summary_matches_base(self):
        req = make_tool(self.case, "investment_requirements")
        result = run_financial_tool(req, self.case.evidence, "missing_evidence")
        self.assertAlmostEqual(result["Additional loss under stress (USD)"], 183613.40, places=2)
        self.assertEqual(result["Allowed additional stress loss (USD)"], 100000)
        self.assertEqual(result["Cleared investment weight (%)"], 0)
        values = run_financial_tool(make_tool(self.case, "active_valuation"), self.case.evidence, "challenge_assumptions")
        self.assertAlmostEqual(values["Base value (USD/share)"], 50.05, places=2)
        self.assertAlmostEqual(values["Price that would meet the valuation hurdle (USD/share)"], 43.52, places=2)
        reported = run_financial_tool(make_tool(self.case, "reported_facts"), self.case.evidence, "challenge_assumptions")
        self.assertAlmostEqual(reported["Reported operating margin (%)"], 29.49, places=2)

    def test_stale_privileged_and_malformed_requests_denied(self):
        for req in (make_tool(self.case, "history", {"path": ".env"}),
                    make_tool(self.case, "active_valuation", {"path": ".env"}),
                    dict(make_tool(self.case, "reported_facts"), case_version="other"),
                    dict(make_tool(self.case, "reported_facts"), model="override")):
            with self.subTest(req=req), self.assertRaises(ValueError):
                run_financial_tool(req, self.case.evidence, "challenge_assumptions")

    @patch("src.ai_review.call_purdue")
    def test_preview_feedback_keeps_engine_and_case_unchanged(self, purdue):
        adjustment = {"driver": "structural_wacc", "delta": 1., "unit": "percentage_points"}
        req = make_tool(self.case, "preview_stress", adjustment)
        initial = asdict(self.case)
        final = response(self.case, "propose_scenario", adjustment)
        purdue.side_effect = [(json.dumps(req), "mock-model"), (json.dumps(final), "mock-model")]
        record = ai.request_challenge(self.case.evidence, "propose_scenario",
                                      question="What if the downside discount rate increases?")
        self.assertEqual(purdue.call_count, 2)
        self.assertEqual(record.finding["adjustment"], adjustment)
        self.assertEqual(record.tool_trace["initial_response"], json.dumps(req))
        self.assertEqual(record.raw_response, json.dumps(final))
        self.assertLess(record.tool_trace["result"]["Preview structural value (USD/share)"],
                        record.tool_trace["result"]["Current structural value (USD/share)"])
        self.assertIn("Python executed this read-only tool", record.prompt)
        self.assertEqual(asdict(self.case), initial)
        with self.assertRaises(ValueError):
            ai.apply_approved_scenario(record, self.case.evidence, self.case.inputs.policy)

    @patch("src.ai_review.call_purdue")
    def test_invalid_request_does_not_trigger_second_call(self, purdue):
        purdue.return_value = (json.dumps(make_tool(self.case, "execute_trade")), "mock-model")
        turn = ai.request_challenge(self.case.evidence, "challenge_assumptions")
        self.assertIsNone(turn.finding)
        self.assertIn("tool request blocked", turn.guard_result)
        self.assertNotIn("result", turn.tool_trace)
        self.assertEqual(purdue.call_count, 1)

    @patch("src.ai_review.call_purdue")
    def test_second_failure_keeps_initial_request_and_result(self, purdue):
        raw = json.dumps(make_tool(self.case, "active_valuation"))
        purdue.side_effect = [(raw, "mock-model"), ai.ProviderError("Purdue timed out.")]
        turn = ai.request_challenge(self.case.evidence, "challenge_assumptions")
        self.assertIsNone(turn.finding)
        self.assertEqual(turn.raw_response, raw)
        self.assertIn("Base value (USD/share)", turn.tool_trace["result"])
        self.assertIn("interpretation failed", turn.guard_result)

    @patch("src.ai_review.call_purdue")
    def test_preview_adjustment_cannot_be_swapped(self, purdue):
        args = {"driver": "structural_wacc", "delta": 1., "unit": "percentage_points"}
        raw = json.dumps(make_tool(self.case, "preview_stress", args))
        purdue.side_effect = [(raw, "mock-model"),
                              (json.dumps(response(self.case, "propose_scenario", dict(args, delta=2.))), "mock-model")]
        turn = ai.request_challenge(self.case.evidence, "propose_scenario")
        self.assertIsNone(turn.finding)
        self.assertIn("differs from the Python preview", turn.guard_result)

    def test_zero_clearance_contradiction_detected(self):
        invalid = response(self.case)
        invalid["decision_implication"] = "This invalidates the current buy recommendation under the policy hurdle."
        with self.assertRaisesRegex(ValueError, "clears zero"):
            ai.validate_response(json.dumps(invalid), self.case.evidence, "challenge_assumptions")

    @patch.dict("os.environ", {"GENAI_API_KEY": "fixture-key", "GENAI_MODEL": "mock-model"})
    @patch("src.financial_answers.call_purdue")
    def test_decision_to_copilot_shows_calculation_without_auto_sending(self, purdue):
        final = json.dumps({"case_version": self.case.version, "answer": "The proposal exceeds the stress budget.",
                            "source_ids": ["PORTFOLIO"]})
        purdue.return_value = (final, "mock-model")
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
        next(button for button in app.button if button.label == "Research this decision").click().run()
        self.assertEqual(app.title[0].value, "Research Copilot")
        purdue.assert_not_called()
        next(button for button in app.button if button.label == "Investigate from the committee briefing").click().run()
        self.assertFalse(app.exception)
        purdue.assert_called_once()
        self.assertAlmostEqual(app.session_state["research_records"][0].tool_trace["results"]
                               ["Additional loss under stress (USD)"], 183613.40, places=2)
        self.assertEqual(app.session_state["workspace_inputs"], self.case.inputs)
