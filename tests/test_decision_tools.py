"""Advanced finance checks. Locked-record tests use synthetic student fixtures."""

from dataclasses import replace
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.ai_review import ProviderError, build_prompt, validate_response
from src.decision_tools import DecisionPreview, maximum_position, preview_decision, reverse_growth
from src.financial_answers import complete_answer, financial_results, prepare_answer, validate_interpretation
from src.integration import evaluate_overlay
from src.locked_record import execute_locked_run, lock_prediction, validate_lock, verify_github_lock
from src.workspace import DEFAULT_INPUTS, calculate_case


class DecisionToolTests(TestCase):
    def setUp(self):
        self.case = calculate_case()

    def test_reverse_values_and_infeasible_result(self):
        solved = reverse_growth(self.case, 55.)
        self.assertAlmostEqual(solved.reached, 55., places=6)
        self.assertAlmostEqual(solved.solution, .0138006522)
        target = self.case.packet.price * 1.15
        failed = reverse_growth(self.case, target)
        self.assertIsNone(failed.solution)
        self.assertAlmostEqual(failed.ceiling, 69.15869945)

    def test_sizing_with_actual_fees_and_funding(self):
        packet, policy = self.case.packet, self.case.inputs.policy
        sized = maximum_position(packet, policy)
        self.assertAlmostEqual(sized.result.buy_dollars, 136155.64, places=2)
        self.assertAlmostEqual(sized.result.trading_cost, 272.58, places=2)
        self.assertAlmostEqual(sized.result.funding_sale_dollars, 136428.22, places=2)
        self.assertEqual(sized.result.modeled_eligible_weight, 0)
        self.assertAlmostEqual(-sized.result.stress[-1].incremental_pnl, 100000., places=6)
        over = evaluate_overlay(packet, replace(policy, proposed_weight=sized.start_weight + .00001))
        self.assertTrue(over.portfolio_failures)
        cap = maximum_position(packet, replace(policy, max_direct_weight=.005))
        self.assertAlmostEqual(cap.result.proposed_weights[2], .005)
        self.assertEqual(cap.binding, "Direct issuer cap")
        budget_free = replace(policy, reference_equity_weight=.004, max_incremental_stress_loss=.5)
        funded = maximum_position(packet, budget_free)
        self.assertAlmostEqual(funded.result.funding_sale_dollars, 20000., places=5)
        self.assertEqual(funded.binding, "Available funding")
        self.assertIsNone(maximum_position(packet, replace(policy, min_bond_weight=.8, funding_sleeve="IG bonds")))

    def test_hypothetical_price_propagates_into_stress_and_leaves_history_unchanged(self):
        case = self.case
        price = 40.
        changed = preview_decision(case, assumptions=replace(case.inputs.valuation, wacc=.075),
                                   purchase_price=price, position=.02, loss_budget=.02)
        self.assertTrue(changed.result.valuation_passes)
        self.assertAlmostEqual(changed.result.headroom, changed.packet.cases[1].value_per_share / price - 1)
        self.assertAlmostEqual(changed.result.stress[-1].nflx_repricing,
                               changed.packet.cases[-1].value_per_share / price - 1)
        self.assertGreater(changed.result.modeled_eligible_weight, 0.)
        self.assertEqual(changed.result.cleared_weight, 0.)
        self.assertEqual(changed.packet.price, 86.12)
        self.assertEqual(case, calculate_case())
        with self.assertRaises(ValueError):
            preview_decision(case, assumptions=case.inputs.valuation, purchase_price=0., position=.02, loss_budget=.02)
        with self.assertRaises(ValueError):
            preview_decision(case, assumptions=case.inputs.valuation, purchase_price=40., position=.9, loss_budget=.02)

    def test_streamlit_preview_and_reset_do_not_apply(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
        app.radio(key="workspace_page").set_value("Risk & Scenarios").run()
        next(row for row in app.number_input if row.label.startswith("Assumed purchase price")).set_value(40.)
        next(button for button in app.button if button.label == "Calculate scenario preview").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["lab_preview"][1].price, 40.)
        self.assertEqual(app.session_state["workspace_inputs"], DEFAULT_INPUTS)
        next(button for button in app.button if button.label == "Reset scenario preview").click().run()
        self.assertIsNone(app.session_state.get("lab_preview"))


class SyntheticPredictionTests(TestCase):
    def setUp(self):
        # This is a synthetic test case, separate from the official record.
        self.case = calculate_case(replace(DEFAULT_INPUTS, policy=replace(DEFAULT_INPUTS.policy, portfolio_value=2222222.)))
        self.payload = dict(ai_off=True, field="position", new=4.25, metric="buy_usd", direction="Decrease",
                            magnitude=10., rationale="Synthetic fixture for lock integrity.",
                            decision="Synthetic fixture for decision comparison.")

    def raw(self):
        return json.dumps(lock_prediction(self.case, **self.payload)).encode()

    def test_lock_validation_and_tamper_rejection(self):
        raw = self.raw()
        self.assertTrue(validate_lock(raw, self.case)["ai_off_attested"])
        changed = json.loads(raw)
        changed["prediction"]["new"] = 4.47
        with self.assertRaisesRegex(ValueError, "hash"):
            validate_lock(json.dumps(changed).encode(), self.case)
        with self.assertRaises(ValueError):
            validate_lock(raw, calculate_case())
        with self.assertRaises(ValueError):
            lock_prediction(self.case, **{**self.payload, "ai_off": False})

    @patch("src.locked_record.preview_decision")
    @patch("src.locked_record.verify_github_lock", side_effect=ValueError("Not on GitHub yet"))
    def test_no_changed_result_before_github_proof(self, proof, preview):
        with self.assertRaisesRegex(ValueError, "Not on GitHub"):
            execute_locked_run(self.case, self.raw(), "a" * 40, "main")
        proof.assert_called_once()
        preview.assert_not_called()

    @patch("src.locked_record._git")
    def test_synthetic_github_commit_must_match_bytes_and_branch(self, git):
        raw = self.raw()
        commit, tip = "a" * 40, "b" * 40
        git.side_effect = [b"", b"https://github.com/example/demo.git\n", raw,
                           f"{tip}\trefs/heads/main\n".encode(), b""]
        result = verify_github_lock(raw, commit, "main")
        self.assertEqual(result["github_tip"], tip)
        git.assert_called_with("merge-base", "--is-ancestor", commit, tip)
        git.side_effect = [b"", b"https://github.com/example/demo.git\n", b"tampered"]
        with self.assertRaisesRegex(ValueError, "differs"):
            verify_github_lock(raw, commit, "main")

    @patch("src.locked_record.verify_github_lock", return_value={"commit": "synthetic"})
    @patch("src.locked_record.preview_decision")
    def test_compare_synthetic_outcome_after_proof(self, preview, _proof):
        result = replace(self.case.result, buy_dollars=self.case.result.buy_dollars - 12.)
        preview.return_value = DecisionPreview(self.case.packet, result, 86.12, 1000.)
        record = execute_locked_run(self.case, self.raw(), "a" * 40, "main")
        self.assertEqual(record["comparison"]["signed_delta"], -12.)
        self.assertEqual(record["comparison"]["magnitude_error"], 2.)
        self.assertTrue(record["comparison"]["direction_matches"])


class NumericalEvidenceTests(TestCase):
    def test_typed_claims_match_metric_source_and_rounding(self):
        evidence = calculate_case().evidence
        values, sources = financial_results("company", evidence)
        row = prepare_answer(evidence, "Explain reported results", "company", values, sources)
        item = {"metric": "Reported revenue (USD millions)", "source": "SEC-FY",
                "value": 45.18, "unit": "USD billions", "decimals": 2}
        margin = {"metric": "Reported operating margin (%)", "source": "SEC-FY",
                  "value": 2949, "unit": "bp", "decimals": 0}
        reply = {"case_version": row.case_version, "source_ids": ["SEC-FY"],
                 "answer": "Reported margins describe operating profitability.", "claims": [item, margin]}
        verified = validate_interpretation(json.dumps(reply), row)["verified_claims"]
        self.assertEqual(verified[0]["class"], "Reported financial fact")
        self.assertEqual(verified[1]["class"], "Calculated from reported inputs")
        for edits in ({"metric": "Operating cash flow (USD millions)"}, {"unit": "USD/share"},
                      {"source": "SEC-TRENDS"}, {"value": 1e300}, {"value": 45.17}):
            with self.subTest(edits=edits), self.assertRaises(ValueError):
                validate_interpretation(json.dumps({**reply, "claims": [{**item, **edits}]}), row)
        blocked = complete_answer(row, raw=json.dumps({**reply, "claims": [{**item, "value": 11}]}), model="fixture")
        self.assertIsNone(blocked.finding)
        self.assertEqual(blocked.tool_trace["results"], values)
        with patch("src.financial_answers.call_purdue", side_effect=ProviderError("Offline")):
            self.assertEqual(complete_answer(row).tool_trace["results"], values)

    def test_two_sided_review_requires_two_filing_references(self):
        evidence = calculate_case().evidence
        question = "Challenge both higher and lower estimates of Netflix's valuation."
        action = "challenge_assumptions"
        self.assertIn("valuation_sources", build_prompt(evidence, action, question=question))
        reply = {"case_version": evidence["case_version"], "research_action": action, "claim": "Content spending may support retention.",
                 "concern": "Content commitments may limit flexibility.", "verification_step": "Compare the disclosure with cash forecasts.",
                 "driver": "content_costs", "decision_implication": "Test whether the value range is robust.",
                 "limitations": "The filing does not establish customer retention from that spend.",
                 "adjustment": None, "evidence_ids": ["NETFLIX-CONTENT", "BRIDGE"]}
        with self.assertRaisesRegex(ValueError, "valuation_sources"):
            validate_response(json.dumps(reply), evidence, action, question=question)
        reply["valuation_sources"] = {"higher": "NETFLIX-CONTENT", "lower": "NETFLIX-CONTENT"}
        self.assertTrue(validate_response(json.dumps(reply), evidence, action, question=question))
        reply["valuation_sources"]["lower"] = "BRIDGE"
        with self.assertRaisesRegex(ValueError, "Netflix disclosure"):
            validate_response(json.dumps(reply), evidence, action, question=question)
