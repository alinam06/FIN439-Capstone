from dataclasses import replace
import unittest

from src import portfolio, valuation
from src.integration import OverlayPolicy, evaluate_overlay, historical_packet


class ValuationTests(unittest.TestCase):
    def test_original_known_answers(self):
        self.assertEqual(len(valuation.run_checks()), 11)
        expected = {"low": 42.13, "base": 51.20, "high": 60.33, "structural_impairment": 15.57}
        for name, assumption in valuation.CASES.items():
            with self.subTest(name=name):
                result = valuation.value(valuation.forecast(assumption), assumption)
                self.assertEqual(round(result["price"], 2), expected[name])

    def test_operating_cash_and_brazil(self):
        base = valuation.forecast()
        self.assertEqual([row["deposit"] for row in base], [700, 0, 0, 0, 0])
        before = valuation.value(base)
        after = valuation.value(base, operating_cash=5000)
        self.assertEqual(before["ev"], after["ev"])
        self.assertAlmostEqual(before["equity"] - after["equity"], 5000)
        self.assertAlmostEqual(before["price"] - after["price"], 5000 / valuation.SHARES)
        with self.assertRaises(ValueError):
            valuation.value(base, operating_cash=10000)


class OverlayTests(unittest.TestCase):
    def setUp(self):
        self.packet = historical_packet()

    def test_project2_known_answers(self):
        result = portfolio.analyze(portfolio.Mandate())
        self.assertAlmostEqual(result.max_net_return, .0711)
        self.assertAlmostEqual(result.portfolios[1].net_return, .0665)
        self.assertAlmostEqual(result.portfolios[1].volatility, .10461357464497617)
        self.assertAlmostEqual(result.portfolios[2].volatility, .12097559411862069)
        with self.assertRaises(ValueError):
            portfolio.long_only_weights((.61, .40, -.01), 3)

    def test_self_financing_and_stress_reconciliation(self):
        policy = OverlayPolicy()
        result = evaluate_overlay(self.packet, policy)
        self.assertAlmostEqual(sum(result.proposed_weights), 1)
        self.assertTrue(all(weight >= 0 for weight in result.proposed_weights))
        self.assertAlmostEqual(result.funding_sale_dollars, result.buy_dollars + result.trading_cost)
        self.assertAlmostEqual(result.trading_cost, .001 * (result.buy_dollars + result.funding_sale_dollars))
        self.assertAlmostEqual(result.buy_dollars, 250_000)
        case = result.stress[-1]
        independently_revalued = (
            (3_000_000 - result.funding_sale_dollars) * .90 + 2_000_000
            + 250_000 * self.packet.cases[-1].value_per_share / 86.12
        )
        self.assertEqual(case.reference_pnl, -300_000)
        self.assertAlmostEqual(case.proposed_pnl, independently_revalued - 5_000_000)
        self.assertAlmostEqual(case.incremental_pnl, case.proposed_pnl - case.reference_pnl)
        zero = evaluate_overlay(self.packet, replace(policy, proposed_weight=0))
        self.assertTrue(all(case.incremental_pnl == 0 for case in zero.stress))

    def test_invalid_or_incompatible_inputs(self):
        for overrides in (
            {"security": ("DIS", "other")}, {"currency": "EUR"}, {"share_basis": "pre-split"},
            {"price_basis": "adjusted close"}, {"price": 861.2}, {"price_at": self.packet.analysis_at},
            {"source_version": "November data"}, {"model_version": "unknown"},
            {"validation_status": "pending"}, {"cases": self.packet.cases[:-1]},
            {"operating_cash_millions": float("nan")},
        ):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                evaluate_overlay(replace(self.packet, **overrides))
        for policy in (OverlayPolicy(proposed_weight=.60), OverlayPolicy(equity_shock=-1.2),
                       OverlayPolicy(proposed_weight=-.01)):
            with self.assertRaises(ValueError):
                evaluate_overlay(self.packet, policy)

    def test_issuer_signal_flows_and_mandate_independently_blocks(self):
        historical = evaluate_overlay(self.packet)
        self.assertFalse(historical.valuation_passes)
        self.assertEqual(historical.modeled_eligible_weight, 0)
        # Synthetic contract fixture only, separate from the historical case and locked experiment.
        cases = tuple(replace(case, value_per_share=case.value_per_share + 60,
                              all_cash_value_per_share=case.all_cash_value_per_share + 60)
                      for case in self.packet.cases)
        packet = replace(self.packet, cases=cases)
        synthetic = evaluate_overlay(packet)
        self.assertTrue(synthetic.valuation_passes)
        self.assertGreater(synthetic.modeled_eligible_weight, 0)
        self.assertAlmostEqual(synthetic.stress[-1].incremental_pnl - historical.stress[-1].incremental_pnl,
                               250_000 * 60 / 86.12)
        self.assertEqual(synthetic.cleared_weight, 0)
        self.assertTrue(synthetic.evidence_gaps)
        for policy in (OverlayPolicy(max_direct_weight=.03), OverlayPolicy(min_bond_weight=.50),
                       OverlayPolicy(max_stress_loss=.01)):
            blocked = evaluate_overlay(packet, policy)
            self.assertTrue(blocked.valuation_passes)
            self.assertTrue(blocked.portfolio_failures)
            self.assertEqual(blocked.modeled_eligible_weight, 0)


if __name__ == "__main__":
    unittest.main()
