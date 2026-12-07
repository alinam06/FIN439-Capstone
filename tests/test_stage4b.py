"""Deterministic UI/data checks and explicitly mocked Purdue transport."""

from collections import deque
from datetime import datetime
from io import BytesIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src import ai_review as ai, charts
from src.provider_state import monthly_coverage_status
from src.reported_facts import reported_facts, reported_trend
from src.workspace import calculate_case


APP = Path(__file__).resolve().parents[1] / "app.py"


def finding(evidence):
    return {"case_version": evidence["case_version"], "research_action": "challenge_assumptions",
            "claim": "Reported profitability needs a cash conversion check.",
            "evidence_ids": ["SEC-FY", "BRIDGE"], "fact_refs": ["sec_ebit", "base_value"],
            "concern": "Content spending can shift cash conversion relative to reported operating profitability.",
            "driver": "content_costs", "verification_step": "Compare reported operating cash generation with the filing notes.",
            "adjustment": None, "decision_implication": "Operating sensitivity may affect the investment hurdle.",
            "limitations": "The disclosed figures do not establish subsequent business outcomes."}


class ResearchGuardTests(unittest.TestCase):
    def test_metric_refs_must_resolve_and_cite_source(self):
        evidence = calculate_case().evidence
        valid = finding(evidence)
        self.assertEqual(ai.validate_response(json.dumps(valid), evidence, "challenge_assumptions"), valid)
        for invalid in (dict(valid, fact_refs=["invented"]), dict(valid, evidence_ids=["SEC-FY"]),
                        dict(valid, concern="Model claims an unsupported $90 value.")):
            with self.assertRaises(ValueError):
                ai.validate_response(json.dumps(invalid), evidence, "challenge_assumptions")

    def test_quoted_context_bounded_and_contact_rejected(self):
        evidence = calculate_case().evidence
        prompt = ai.build_prompt(evidence, "challenge_assumptions", question="Why?",
                                 history=("old topic", "Earlier question A?", "Earlier question B?", "Earlier question C?"))
        self.assertNotIn("old topic", prompt)
        self.assertIn("Earlier question A?", prompt)
        self.assertIn('Current question: "Why?"', prompt)
        with self.assertRaises(ValueError):
            ai.build_prompt(evidence, "challenge_assumptions", question="Contact private@example.com")

    def test_scenario_can_report_insufficient_evidence_without_execution(self):
        evidence = calculate_case().evidence
        payload = dict(finding(evidence), research_action="propose_scenario", adjustment=None,
                       evidence_ids=["SEC-FY", "GAPS"], fact_refs=["sec_ebit"], insufficient_evidence=True)
        reply = ai.validate_response(json.dumps(payload), evidence, "propose_scenario")
        self.assertIsNone(reply["adjustment"])
        invalid = dict(payload, adjustment={"driver": "structural_wacc", "delta": .5, "unit": "percentage_points"})
        with self.assertRaises(ValueError):
            ai.validate_response(json.dumps(invalid), evidence, "propose_scenario")

    def test_rate_window_allows_twenty_then_releases_after_minute(self):
        with patch("src.ai_review._request_times", deque()), patch("src.ai_review.monotonic") as clock:
            clock.return_value = 10
            for _ in range(20):
                ai._reserve_purdue_request()
            with self.assertRaises(ai.ProviderError):
                ai._reserve_purdue_request()
            clock.return_value = 70
            ai._reserve_purdue_request()


class ResearchAppTests(unittest.TestCase):
    @patch.dict("os.environ", {"GENAI_API_KEY": "fixture-key", "GENAI_MODEL": ""})
    @patch("src.ai_review.build_opener")
    def test_question_uses_guarded_purdue_transport_and_archives_thread(self, opener):
        evidence = calculate_case().evidence
        sent = []
        answer = "Reported profitability improved alongside stronger operating cash generation."
        replies = iter(({"case_version": evidence["case_version"], "answer": answer, "source_ids": ["SEC-FY"]},
                        {"case_version": evidence["case_version"], "answer": "Operations retained more revenue as profit.",
                         "source_ids": ["SEC-FY"]}))

        def receive(request, timeout):
            sent.append((request.full_url, json.loads(request.data)))
            response = {"model": "gpt-oss:120b", "choices": [{"message": {"content": json.dumps(next(replies))}}]}
            return BytesIO(json.dumps(response).encode())

        opener.return_value.open.side_effect = receive
        app = AppTest.from_file(str(APP), default_timeout=12).run()
        app.radio(key="workspace_page").set_value("AI Research Copilot").run()
        app.chat_input[0].set_value("How strong is reported operating performance?").run()
        self.assertFalse(app.exception)
        record = app.session_state["research_records"][0]
        self.assertEqual(record.model, "gpt-oss:120b")
        self.assertEqual(record.disposition, "pending")
        self.assertEqual(record.prompt, sent[0][1]["messages"][0]["content"])
        self.assertTrue(sent[0][0].endswith("/chat/completions"))
        self.assertNotIn("fixture-key", record.prompt)
        app.chat_input[0].set_value("Explain that in simpler terms.").run()
        self.assertFalse(app.exception)
        self.assertIn(f'"previous_validated_answer": "{answer}"', sent[1][1]["messages"][0]["content"])
        self.assertEqual(app.session_state["research_records"][1].finding["answer"],
                         "Operations retained more revenue as profit.")
        result_cards = [item for item in app.get("html") if 'class="bp-figures"' in item.proto.body]
        self.assertEqual(len(result_cards), 1)
        self.assertEqual(result_cards[0].proto.body.count("<dt>"), 4)
        self.assertTrue(any("same figures and sources" in item.value for item in app.caption))
        next(button for button in app.button if button.label == "New chat").click().run()
        self.assertEqual(len(app.session_state["research_records"]), 2)
        self.assertFalse(app.chat_input[0].value)
        self.assertIsNone(app.session_state.get("approved_scenario"))
        self.assertEqual(len(sent), 2)


class ProductTests(unittest.TestCase):
    def test_allocation_ranges_are_two_contiguous_rows(self):
        result = calculate_case().result
        rows = charts.allocation_segments(result)
        for label, truth in (("Reference", result.reference_weights), ("Proposed", result.proposed_weights)):
            actual = [row for row in rows if row["Portfolio"] == label]
            expected = [weight for weight in truth if weight > 0]
            self.assertEqual(len(actual), len(expected))
            start = 0.
            for segment, weight in zip(actual, expected, strict=True):
                self.assertAlmostEqual(segment["Start"], start)
                self.assertAlmostEqual(segment["End"] - segment["Start"], weight)
                start += weight
            self.assertAlmostEqual(start, 1)
        markup = charts.allocation_chart(result)
        self.assertEqual(markup.count('class="allocation-bar"'), 2)
        self.assertLess(markup.index("<h4>Reference"), markup.index("<h4>Proposed"))
        self.assertIn(f"Direct NFLX: {result.proposed_weights[-1]:.2%}", markup)

    def test_comparatives_and_stale_label(self):
        facts, reconciled = reported_facts(None)
        self.assertFalse(reconciled)
        trend = reported_trend(facts)
        self.assertEqual([row["Year"] for row in trend], [2023, 2024, 2025])
        self.assertAlmostEqual(trend[-1]["Operating margin"], 13326.603 / 45183.036)
        time = datetime.fromisoformat("2027-03-01T12:00:00-05:00")
        self.assertEqual(monthly_coverage_status("2027-02-26", time), "Latest completed month cached")
        self.assertIn("Stale", monthly_coverage_status("2027-01-29", time))
