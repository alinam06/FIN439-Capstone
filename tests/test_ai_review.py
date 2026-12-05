"""Fixtures and mocked transport only. No genuine AI evidence is generated."""

from dataclasses import replace
from io import BytesIO
import json
import os
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from src import ai_review as ai
from src.integration import DEMO_POLICY, evaluate_overlay, historical_packet


def scenario_fixture(evidence):
    return {
        "case_version": evidence["case_version"],
        "research_action": "propose_scenario",
        "claim": "Structural revenue resilience needs a separate challenge.",
        "evidence_ids": ["NETFLIX-CONTENT", "FORECAST", "PORTFOLIO"],
        "concern": "Unrecognized content obligations can narrow flexibility after a subscriber demand shock.",
        "driver": "structural_revenue_growth",
        "verification_step": "Inspect the maturity schedule and verify whether timing overlaps with forecast cash commitments.",
        "adjustment": {"driver": "structural_revenue_growth", "delta": -0.5, "unit": "percentage_points"},
        "decision_implication": "Weaker growth could worsen the funded overlay downside and trigger additional review.",
        "limitations": "The disclosure establishes contractual exposure but does not establish revenue sensitivity.",
    }


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.packet = historical_packet()
        self.result = evaluate_overlay(self.packet, DEMO_POLICY)
        self.evidence = ai.prepare_evidence_packet(self.packet, DEMO_POLICY, self.result)
        self.finding = scenario_fixture(self.evidence)
        self.raw = json.dumps(self.finding)

    def manual(self):
        return ai.import_manual_response(self.evidence, "propose_scenario", self.raw, "Fixture model",
                                         genuine=True)

    def test_structure_and_supported_actions(self):
        self.assertEqual(ai.validate_response(self.raw, self.evidence, "propose_scenario"), self.finding)
        for action in ("challenge_assumptions", "missing_evidence"):
            data = dict(self.finding, research_action=action, driver="revenue", adjustment=None)
            self.assertEqual(ai.validate_response(json.dumps(data), self.evidence, action), data)
        self.assertIn("NETFLIX-CONTENT", ai.build_prompt(self.evidence, "propose_scenario"))

    def test_malformed_schema_and_unauthorized_output(self):
        missing = self.finding.copy()
        del missing["limitations"]
        bad = (
            "not json", "[]", '{"case_version":"x","case_version":"y"}', json.dumps(missing),
            json.dumps(dict(self.finding, evidence_ids=["UNKNOWN"])),
            json.dumps(dict(self.finding, concern="The model proves 35% expected return.")),
            json.dumps(dict(self.finding, recommendation="APPROVE")),
            json.dumps(dict(self.finding, decision_implication="The committee should buy the issuer.")),
        )
        for raw in bad:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                ai.validate_response(raw, self.evidence, "propose_scenario")

    def test_financial_adjustment_guards(self):
        base = self.finding["adjustment"]
        for adjustment in (dict(base, unit="decimal"), dict(base, delta=-4), dict(base, delta=True),
                           dict(base, delta=float("nan")), dict(base, driver="portfolio_weight")):
            with self.subTest(adjustment=adjustment), self.assertRaises(ValueError):
                ai.validate_response(json.dumps(dict(self.finding, adjustment=adjustment)),
                                     self.evidence, "propose_scenario")

    def test_manual_preserves_raw_and_requires_real_response_confirmation(self):
        row = self.manual()
        self.assertEqual(row.raw_response, self.raw)
        self.assertEqual(row.route, "manual")
        self.assertIn(self.evidence["case_version"], row.prompt)
        self.assertEqual(row.disposition, "pending")
        with self.assertRaises(ValueError):
            ai.import_manual_response(self.evidence, "propose_scenario", self.raw, "Fixture model",
                                      genuine=False)
        failed = ai.import_manual_response(self.evidence, "propose_scenario", "not json", "Fixture model",
                                           genuine=True)
        self.assertIsNone(failed.finding)
        self.assertEqual(failed.raw_response, "not json")

    def test_policy_change_invalidates_response_and_review(self):
        policy = replace(DEMO_POLICY, proposed_weight=.04)
        evidence = ai.prepare_evidence_packet(self.packet, policy, evaluate_overlay(self.packet, policy))
        self.assertNotEqual(evidence["case_version"], self.evidence["case_version"])
        with self.assertRaisesRegex(ValueError, "stale"):
            ai.validate_response(self.raw, evidence, "propose_scenario")
        with self.assertRaises(ValueError):
            ai.record_disposition(self.manual(), evidence, "accepted", "I reviewed the original source.",
                                  source_verified=True)

    def test_review_and_system_use_gates(self):
        row = self.manual()
        version = self.evidence["case_version"]
        self.assertFalse(ai.system_review_ready([row], version))
        with self.assertRaises(ValueError):
            ai.record_disposition(row, self.evidence, "accepted", "I checked supporting material.",
                                  source_verified=False)
        corrected = ai.record_disposition(row, self.evidence, "corrected",
                                          "I checked the filing and narrowed the claim to contractual flexibility.",
                                          source_verified=True)
        self.assertEqual(corrected.raw_response, self.raw)
        self.assertFalse(ai.system_review_ready([corrected, row], version))
        self.assertTrue(ai.system_review_ready([corrected], version))
        unresolved = ai.record_disposition(row, self.evidence, "unresolved",
                                          "The independent financial review is still outstanding.",
                                          source_verified=False)
        self.assertFalse(ai.system_review_ready([unresolved], version))
        rejected = ai.record_disposition(row, self.evidence, "rejected", "I verified the source excludes this claim.",
                                         source_verified=True)
        self.assertTrue(ai.system_review_ready([rejected], version))
        self.assertFalse(ai.system_review_ready([replace(rejected, route="fixture")], version))
        with self.assertRaises(ValueError):
            ai.apply_approved_scenario(corrected, self.evidence, DEMO_POLICY)

    def test_approval_propagates_and_creates_new_case(self):
        row = self.manual()
        with self.assertRaises(ValueError):
            ai.apply_approved_scenario(row, self.evidence, DEMO_POLICY)
        approved = ai.record_disposition(row, self.evidence, "accepted", "I checked the financial pathway and bounds.",
                                         source_verified=True)
        with self.assertRaises(ValueError):
            ai.apply_approved_scenario(approved, self.evidence, replace(DEMO_POLICY, equity_shock=-.12))
        adjustment, packet, result = ai.apply_approved_scenario(approved, self.evidence, DEMO_POLICY)
        self.assertEqual(packet.cases[:3], self.packet.cases[:3])
        self.assertLess(packet.cases[-1].value_per_share, self.packet.cases[-1].value_per_share)
        self.assertLess(result.stress[-1].incremental_pnl, self.result.stress[-1].incremental_pnl)
        self.assertEqual(result.cleared_weight, 0)
        wacc = historical_packet(adjustment={"driver": "structural_wacc", "delta": 2,
                                             "unit": "percentage_points"})
        self.assertEqual(wacc.cases[:3], self.packet.cases[:3])
        self.assertLess(wacc.cases[-1].value_per_share, self.packet.cases[-1].value_per_share)
        case = ai.prepare_evidence_packet(packet, DEMO_POLICY, result, adjustment)
        self.assertNotEqual(case["case_version"], self.evidence["case_version"])
        self.assertFalse(ai.system_review_ready([approved], case["case_version"], self.evidence["case_version"]))
        self.assertFalse(ai.system_review_ready([
            replace(approved, case_version=case["case_version"]), row,
        ], case["case_version"], self.evidence["case_version"]))

    def test_stage3_default_separates_incremental_limit(self):
        self.assertIn("Incremental structural stress loss budget", self.result.portfolio_failures)
        self.assertAlmostEqual(self.result.stress[-1].incremental_pnl, -183_613.40033698693)
        self.assertTrue(any("liquidity reserve" in gap for gap in self.result.evidence_gaps))
        self.assertEqual(self.result.modeled_eligible_weight, 0)


class MockedPurdueTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"GENAI_API_KEY": "test-transport-secret", "GENAI_MODEL": "test-model"})
        self.env.start()
        self.addCleanup(self.env.stop)

    @patch("src.ai_review.build_opener")
    def test_documented_endpoints_and_request_payload(self, opener):
        packet = historical_packet()
        evidence = ai.prepare_evidence_packet(packet, DEMO_POLICY, evaluate_overlay(packet, DEMO_POLICY))
        response = {"model": "test-model", "choices": [{"message": {"content": json.dumps(scenario_fixture(evidence))}}]}
        service = opener.return_value
        service.open.side_effect = [
            BytesIO(b'{"data":[{"id":"test-model"}]}'), BytesIO(json.dumps(response).encode()),
        ]
        self.assertEqual(ai.available_models(), ("test-model",))
        record = ai.request_challenge(evidence, "propose_scenario")
        self.assertIsNotNone(record.finding)
        self.assertEqual(record.route, "purdue_api")
        get, post = [call.args[0] for call in service.open.call_args_list]
        self.assertEqual(get.full_url, "https://genai.rcac.purdue.edu/api/models")
        self.assertEqual(post.full_url, "https://genai.rcac.purdue.edu/api/chat/completions")
        self.assertEqual(post.get_header("Authorization"), "Bearer test-transport-secret")
        self.assertEqual(json.loads(post.data), {
            "model": "test-model", "stream": False, "messages": [{"role": "user", "content": record.prompt}],
        })
        self.assertNotIn("test-transport-secret", post.data.decode())
        self.assertNotIn("test-transport-secret", record.prompt)

    @patch("src.ai_review.build_opener")
    def test_authentication_connection_and_rate_errors_are_safe(self, opener):
        for exc, match in ((HTTPError("x", 401, "test-transport-secret", None, None), "denied access"),
                           (HTTPError("x", 429, "test-transport-secret", None, None), "rate limit"),
                           (URLError("test-transport-secret"), "connection failed")):
            opener.return_value.open.side_effect = exc
            with self.subTest(exc=exc), self.assertRaisesRegex(ai.ProviderError, match) as caught:
                ai.available_models()
            self.assertNotIn("test-transport-secret", str(caught.exception))
        with patch.dict(os.environ, {"GENAI_API_KEY": ""}):
            with self.assertRaisesRegex(ai.ProviderError, "GENAI_API_KEY"):
                ai.available_models()

    @patch("src.ai_review.build_opener")
    def test_timeout_malformed_and_truncated_responses(self, opener):
        from http.client import IncompleteRead

        for outcome, message in (
            (TimeoutError("private details"), "timed out"),
            (URLError(TimeoutError("private details")), "timed out"),
            (IncompleteRead(b"private details"), "unreadable"),
            (BytesIO(b"<html>private details</html>"), "unreadable"),
            (BytesIO(b'{"choices":[[]]}'), "no completion text"),
            (BytesIO(b'{"choices":[{"finish_reason":"length","message":{"content":"partial"}}]}'),
             "incomplete completion"),
        ):
            if isinstance(outcome, Exception):
                opener.return_value.open.side_effect = outcome
            else:
                opener.return_value.open.side_effect = None
                opener.return_value.open.return_value = outcome
            with self.subTest(message=message), self.assertRaisesRegex(ai.ProviderError, message) as caught:
                ai.call_purdue("public packet")
            self.assertNotIn("private details", str(caught.exception))
