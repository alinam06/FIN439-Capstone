"""Regression patterns from the genuine export, with synthetic prose only."""

from dataclasses import asdict
import json
import unittest

from src import ai_review as ai
from src.formatting import short_usd
from src.workspace import calculate_case
from src.workspace_views import historical_comparison


def citation_pattern(evidence):
    return {
        "case_version": evidence["case_version"], "research_action": "challenge_assumptions",
        "evidence_ids": ["NETFLIX-CONTENT", "structural_pnl"], "driver": "content_costs",
        "claim": "Content commitments are relevant to operating resilience.",
        "concern": "The company has content obligations that warrant review.",
        "verification_step": "Check the source and rerun the stress comparison.",
        "adjustment": None, "decision_implication": "The portfolio stress can inform further review.",
        "limitations": "Future content obligations can vary with production plans.",
    }


class CitationRegressionTests(unittest.TestCase):
    def setUp(self):
        self.case = calculate_case()
        self.evidence = self.case.evidence
        self.body = citation_pattern(self.evidence)

    def blocked(self, body):
        return ai.import_manual_response(self.evidence, "challenge_assumptions",
                                         json.dumps(body), "Synthetic regression", genuine=True)

    def test_genuine_failure_pattern_corrects_exact_metric_placement(self):
        record = self.blocked(self.body)
        self.assertIsNone(record.finding)
        self.assertIn("structural_pnl, is a metric ID", record.guard_result)
        corrected = ai.correct_citation_placement(record, self.evidence)
        self.assertEqual(corrected.finding["fact_refs"], ["structural_pnl"])
        self.assertEqual(corrected.finding["evidence_ids"], ["NETFLIX-CONTENT", "PORTFOLIO"])
        self.assertEqual(corrected.raw_response, record.raw_response)
        self.assertFalse(corrected.source_verified)
        self.assertEqual(corrected.disposition, "pending")
        self.assertFalse(ai.system_review_ready([corrected], self.case.version))

    def test_known_duplicates_normalize_and_unknowns_are_blocked(self):
        self.body["evidence_ids"] = ["NETFLIX-CONTENT", "NETFLIX-CONTENT", "PORTFOLIO"]
        self.body["fact_refs"] = ["structural_pnl", "structural_pnl"]
        record = self.blocked(self.body)
        self.assertEqual(len(record.normalization), 2)
        self.assertEqual(json.loads(record.raw_response), self.body)
        self.assertEqual(record.finding["fact_refs"], ["structural_pnl"])
        self.body["evidence_ids"] = ["NETFLIX-CONTENT", "structural_pnl", "FABRICATED"]
        with self.assertRaisesRegex(ValueError, "unknown or malformed"):
            ai.correct_citation_placement(self.blocked(self.body), self.evidence)

    def test_numeric_narrative_still_fails_after_correct_citations(self):
        self.body["concern"] = "The portfolio will decline by 80 percent."
        with self.assertRaisesRegex(ValueError, "Numerical claims"):
            ai.correct_citation_placement(self.blocked(self.body), self.evidence)

    def test_archive_does_not_count_as_a_live_turn(self):
        original = asdict(self.blocked(self.body))
        original["route"] = "purdue_api"
        row = ai.import_blocked_turn(json.dumps({"records": [original]}).encode(), self.evidence, 1)
        self.assertEqual(row.route, "imported_archive")
        self.assertEqual(row.prompt, original["prompt"])
        self.assertEqual(row.recorded_at_utc, original["recorded_at_utc"])
        repaired = ai.correct_citation_placement(row, self.evidence)
        reviewed = ai.record_disposition(repaired, self.evidence, "accepted", "Reviewed this source independently.",
                                         source_verified=True)
        self.assertFalse(ai.system_review_ready([reviewed], self.case.version))


class UsabilityTests(unittest.TestCase):
    def test_compact_amounts(self):
        self.assertEqual(short_usd(5_000_000), "$5.00M")
        self.assertEqual(short_usd(183_613.40), "$183.6K")
        self.assertEqual(short_usd(-183_613.40), "−$183.6K")

    def test_historical_tradeoff_interpretation(self):
        narrative = historical_comparison(
            {"annualized": .08, "volatility": .12, "max_drawdown": -.10},
            {"annualized": .06, "volatility": .09, "max_drawdown": -.08},
        )
        self.assertIn("higher annualized return (+2.00 pp)", narrative)
        self.assertIn("more volatile (+3.00 pp)", narrative)
        self.assertIn("deeper worst drawdown (-2.00 pp)", narrative)
