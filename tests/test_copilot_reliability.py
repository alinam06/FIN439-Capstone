"""Additional paraphrase and recovery acceptance checks. API calls are synthetic."""

from dataclasses import asdict, replace
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from copilot.recovery import normalize_json, provider_completion
from copilot.registry import REGISTRY, run_financial_tool
from copilot.routing import route_question
from src.ai_review import ProviderError
from src.financial_answers import complete_answer, financial_results, prepare_answer
from src.workspace import DEFAULT_INPUTS, calculate_case

APP = Path(__file__).resolve().parents[1] / "app.py"

UNSEEN_CASES = (
    ("Compare operating profitability with portfolio funding costs.", "multi", "Funding sale (USD)"),
    ("Show operating profit and how much the stake adds to the portfolio loss.", "multi", "Reported operating income (USD millions)"),
    ("Can you put the quote beside its fair value?", "valuation", "Base value (USD/share)"),
    ("How much is Netflix worth under structural deterioration?", "valuation", "Severe deterioration value (USD/share)"),
    ("At which quote does the proposed purchase clear the screen?", "decision", "Highest qualifying whole-cent price (USD/share)"),
    ("How large can the allocation be given the risk budget?", "decision", "Maximum risk-compatible purchase (USD)"),
    ("What uniform sales growth would it take to justify the price?", "reverse_valuation", "Required intrinsic value (USD/share)"),
    ("What implied growth does the reference quote require?", "reverse_valuation", "Highest tested intrinsic value (USD/share)"),
    ("What are liabilities and operating profit from the last filing?", "company", "Debt carrying value (USD millions)"),
    ("Report capital spending and how much cash operations generated.", "company", "PP&E capex (USD millions)"),
    ("How was the transaction funded and what are the portfolio costs?", "portfolio", "Trade cost (USD)"),
    ("Would the issuer qualify under our investment requirements?", "decision", "Approved investment (USD)"),
    ("What if we set the cost of capital to 8.25% and terminal growth to 2.5%?", "base_preview", "Preview base value (USD/share)"),
    ("Lower WACC by twenty basis points.", "base_preview", "Preview valuation upside (%)"),
    ("What if we pay $40 and set the risk budget to 1.5%?", "base_preview", "Assumed purchase price (USD/share)"),
    ("Model the effect of reducing the position to 2%.", "base_preview", "Preview proposed purchase (USD)"),
    ("What if we set WACC to 850 basis points?", "base_preview", "Preview base value (USD/share)"),
    ("Stress-test a scenario where the discount rate in the severe case rises by 75 bps.", "preview_stress",
     "Preview structural value (USD/share)"),
    ("What if structural WACC rises by half a point?", "preview_stress", "Preview structural value (USD/share)"),
    ("What if base WACC rises by -50 bp?", "reject", None),
    ("Assume WACC increases by 1% instead.", "reject", None),
    ("What if WACC is 7.5%, with a different unspecified entry price?", "reject", None),
    ("What if WACC moves to 2%?", "reject", None),
    ("What if we reduce the purchase price by 5 dollars?", "reject", None),
    ("What if base WACC rises by a point and a half?", "reject", None),
    ("What if terminal growth crosses 10%?", "reject", None),
    ("Write a Python script to format the weather.", "decline", None),
    ("Should we buy AAPL on the same policy?", "decline", None),
    ("Chart the historical performance of the strategy.", "decline", None),
    ("Which assumption should we challenge with filing evidence?", "challenge_assumptions", None),
    ("What evidence is missing from the investment decision?", "missing_evidence", None),
)


class CopilotReliabilityTests(TestCase):
    def setUp(self):
        self.case = calculate_case()

    def test_unseen_questions_run_registered_workflows_without_writes(self):
        snapshot = asdict(self.case)
        for question, expected, key in UNSEEN_CASES:
            with self.subTest(question=question):
                route = route_question(question, self.case.evidence)
                self.assertEqual(route.workflow, expected)
                if key:
                    figures, sources = financial_results(route.workflow, self.case.evidence,
                                                         topics=route.topics, parameters=route.arguments)
                    self.assertIn(key, figures)
                    self.assertTrue(sources)
                if expected in ("reject", "decline"):
                    self.assertTrue(route.notice)
        self.assertEqual(asdict(self.case), snapshot)
        self.assertTrue(all(not entry.can_modify for entry in REGISTRY.values()))

    def test_normalization_preserves_quoted_numbers_and_rejects_duplicate_fields(self):
        text = '```json\n{"answer":"comma, }", "x": 2,}\n```'
        normalized, notes = normalize_json(text)
        self.assertEqual(json.loads(normalized), {"answer": "comma, }", "x": 2})
        self.assertEqual(len(notes), 2)
        result, sources = financial_results("valuation", self.case.evidence)
        row = prepare_answer(self.case.evidence, "What is fair value?", "valuation", result, sources)
        raw = '{"case_version":"bad","case_version":"' + row.case_version + '","answer":"Relevant disclosure.","source_ids":["BRIDGE"],}'
        blocked = complete_answer(row, raw=raw, model="mock")
        self.assertIsNone(blocked.finding)
        self.assertIn("duplicate", blocked.guard_result)
        self.assertEqual(blocked.tool_trace["results"], result)

    def test_provider_retry_then_configured_alternate_and_no_early_rate_retry(self):
        calls = []
        audit = []

        def provider(_prompt, *, selected_model):
            calls.append(selected_model)
            if selected_model == "primary":
                raise ProviderError("Synthetic timeout", retryable=True, alternate_ok=True)
            return "valid reply", "actual-served-model"

        with patch("copilot.recovery.sleep") as sleep:
            self.assertEqual(provider_completion(provider, "approved evidence", selected_model="primary",
                                                 fallback_model="alternate", attempts=audit)[1], "actual-served-model")
            sleep.assert_called_once()
        self.assertEqual(calls, ["primary", "primary", "alternate"])
        self.assertEqual(audit[-1]["served_model"], "actual-served-model")
        with patch("copilot.recovery.sleep") as sleep:
            def rate_limited(_prompt):
                raise ProviderError("Synthetic account rate limit", retryable=True, retry_after=60.)
            with self.assertRaises(ProviderError):
                provider_completion(rate_limited, "approved evidence")
            sleep.assert_not_called()

    def test_one_correction_retains_unmodified_original(self):
        results, sources = financial_results("valuation", self.case.evidence)
        row = prepare_answer(self.case.evidence, "How much is Netflix worth?", "valuation", results, sources)
        invalid = "I could not format this initial answer."
        valid = json.dumps({"case_version": row.case_version, "answer": "The quote exceeds the base valuation.",
                            "source_ids": ["BRIDGE"]})
        with patch("src.financial_answers.call_purdue", side_effect=[(invalid, "primary"), (valid, "served")]) as provider:
            completed = complete_answer(row, recover=True)
        self.assertEqual(provider.call_count, 2)
        self.assertEqual(completed.tool_trace["initial_response"], invalid)
        self.assertEqual(completed.raw_response, valid)
        self.assertEqual(completed.model, "served")
        self.assertIsNotNone(completed.finding)

    def test_invalid_or_privileged_registry_input_cannot_run(self):
        for tool, args, action in (
            ("base_preview", {"wacc": 5, "terminal_growth": 6}, "local_preview"),
            ("base_preview", {"wacc": 8}, "propose_scenario"),
            ("preview_stress", {"driver": "structural_wacc", "delta": .5, "unit": "fraction"}, "propose_scenario"),
            ("market_summary", {}, "challenge_assumptions"),
        ):
            with self.subTest(tool=tool, args=args), self.assertRaises(ValueError):
                run_financial_tool({"case_version": self.case.version, "tool": tool, "arguments": args},
                                   self.case.evidence, action)

    @patch.dict("os.environ", {"GENAI_API_KEY": ""})
    def test_paraphrased_preview_followup_and_case_change_stay_isolated(self):
        app = AppTest.from_file(str(APP)).run()
        app.radio(key="workspace_page").set_value("AI Research Copilot").run()
        app.chat_input[0].set_value("What if we pay $40 and use a position of 2%?").run()
        self.assertFalse(app.exception)
        row = app.session_state["research_records"][-1]
        self.assertEqual(row.tool_trace["results"]["Assumed purchase price (USD/share)"], 40)
        app.chat_input[0].set_value("Can you rephrase that?").run()
        self.assertEqual(app.session_state["research_records"][-1].tool_trace["workflow"], "base_preview")
        self.assertEqual(app.session_state["workspace_inputs"], DEFAULT_INPUTS)
        self.assertIsNone(app.session_state.get("approved_scenario"))
        app.session_state["workspace_inputs"] = replace(DEFAULT_INPUTS, policy=replace(DEFAULT_INPUTS.policy,
                                                                                       portfolio_value=4000000.))
        app.run()
        app.chat_input[0].set_value("Can you rephrase that?").run()
        latest = app.session_state["research_records"][-1]
        self.assertEqual(latest.tool_trace["workflow"], "decline")
        self.assertNotEqual(latest.case_version, row.case_version)
        self.assertFalse(app.exception)
