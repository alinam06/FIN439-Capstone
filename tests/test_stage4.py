from dataclasses import replace
from datetime import UTC, date, datetime
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
from streamlit.testing.v1 import AppTest

from src.historical_analytics import ReturnWindow, align_returns, annual_risk, drawdown, performance, portfolio_path
from src.research_data import DataUnavailable, SYMBOLS
from src.workspace import DEFAULT_INPUTS, calculate_case, export_case, restore_case

APP = Path(__file__).resolve().parents[1] / "app.py"


def snapshots():
    days = ("2025-12-31", "2026-01-30", "2026-02-27", "2026-03-31")
    return {symbol: {"dataset": symbol, "retrieved_at": "2026-04-05T00:00:00+00:00",
                     "months": [{"date": day, "adjusted_close_usd": price}
                                for day, price in zip(days, prices, strict=True)]}
            for symbol, prices in zip(SYMBOLS, ([100, 110, 121, 133.1], [100, 90, 99, 89.1], [100, 100, 101, 101]), strict=True)}


class HistoricalTests(unittest.TestCase):
    def test_consecutive_returns_and_cutoff(self):
        source = snapshots()
        window = align_returns(source, 3)
        self.assertEqual(len(window.dates), 4)
        np.testing.assert_allclose(window.monthly_returns, [[.10, -.10, 0.], [.10, .10, .01], [.10, -.10, 0.]])
        with self.assertRaisesRegex(ValueError, "unavailable"):
            align_returns(source, 2, cutoff=datetime(2026, 1, 23, 21, 6, 33, tzinfo=UTC))
        earlier = align_returns(source, 2, cutoff=datetime(2026, 4, 10, tzinfo=UTC))
        self.assertEqual(earlier.dates[0], date(2026, 1, 30))

    def test_incomplete_duplicate_and_mismatched_dates(self):
        source = snapshots()
        source["LQD"]["months"].pop(1)
        with self.assertRaisesRegex(ValueError, "consecutive"):
            align_returns(source, 3)
        source = snapshots()
        source["LQD"]["months"].append(source["LQD"]["months"][0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            align_returns(source, 3)
        source = snapshots()
        source["LQD"]["months"][1]["date"] = "2026-01-29"
        with self.assertRaisesRegex(ValueError, "disagree"):
            align_returns(source, 3)

    def test_covariance_sample_and_annualization(self):
        vol, covariance, correlation = annual_risk([[.10, .05, 0], [-.10, -.05, 0]])
        self.assertAlmostEqual(covariance[0, 0], .24)
        self.assertAlmostEqual(covariance[0, 1], .12)
        self.assertAlmostEqual(vol[1], np.sqrt(.06))
        self.assertAlmostEqual(correlation[1, 0], 1.)
        self.assertTrue(np.isnan(correlation[0, 2]))

    def test_historical_funding_fees_and_drift(self):
        window = ReturnWindow((date(2026, 1, 30), date(2026, 2, 27), date(2026, 3, 31)),
                              np.array([[.20, .1, 0], [-.2, -.1, .05]]), {})
        start = (0, .6, .4)
        bench = portfolio_path(window, start, initial_weights=start, start=1000.)
        np.testing.assert_allclose(bench.nav, [1000, 1060, 1014])
        overlay = portfolio_path(window, (.1, .5, .4), initial_weights=start, start=1000., trade_rate=.01)
        fee = 2 / (1 - .008)
        self.assertAlmostEqual(overlay.trading_cost, fee)
        self.assertAlmostEqual(overlay.nav[1], (1000-fee) * 1.07)
        self.assertAlmostEqual(overlay.nav[2], (1000-fee) * (.1*1.2*.8 + .5*1.1*.9 + .4*1.05))
        self.assertAlmostEqual(drawdown(bench.nav)[-1], 1014 / 1060 - 1)
        self.assertAlmostEqual(performance(bench.nav)["annualized"], 1.014**6 - 1)

    def test_rebalance_and_recurring_fee(self):
        window = ReturnWindow((date(2025, 11, 28), date(2025, 12, 31), date(2026, 1, 30)),
                              np.array([[0, .1, 0], [0, 0, .1]]), {})
        start = (0, .6, .4)
        path = portfolio_path(window, start, initial_weights=start, annual_fee=.12, start=1000.)
        self.assertAlmostEqual(path.nav[-1], 1060 * 1.04 * .88**(2/12))
        self.assertGreater(path.recurring_cost, 0)


class RestorationTests(unittest.TestCase):
    def test_import_recomputes_and_checks_schema(self):
        payload = json.loads(export_case(calculate_case()))
        payload["result"] = {"cleared_weight": 1, "base": 900, "ai_approved": True}
        restored = restore_case(json.dumps(payload))
        self.assertEqual(restored.result.cleared_weight, 0)
        self.assertAlmostEqual(restored.packet.cases[1].value_per_share, 50.04522706, places=6)
        payload["inputs"]["policy"]["proposed_weight"] = "0.2"
        with self.assertRaises(ValueError):
            restore_case(json.dumps(payload))
        with self.assertRaises(ValueError):
            restore_case('{"schema":"wrong","schema":"also wrong"}')

    def test_funding_and_valuation_propagate(self):
        original = calculate_case()
        inputs = replace(DEFAULT_INPUTS, policy=replace(DEFAULT_INPUTS.policy, funding_sleeve="IG bonds"),
                         valuation=replace(DEFAULT_INPUTS.valuation, wacc=.095))
        changed = calculate_case(inputs)
        self.assertLess(changed.packet.cases[1].value_per_share, original.packet.cases[1].value_per_share)
        self.assertLess(changed.result.proposed_weights[1], original.result.proposed_weights[1])
        self.assertNotEqual(changed.version, original.version)
        self.assertEqual(changed.result.cleared_weight, 0)


class NavigationTests(unittest.TestCase):
    @patch.dict("os.environ", {"GENAI_API_KEY": "", "GENAI_MODEL": ""})
    @patch("src.research_data.read_snapshot", return_value=None)
    def test_navigation_propagation_reset_and_offline_market(self, cache):
        app = AppTest.from_file(str(APP), default_timeout=10).run()
        self.assertFalse(app.exception)
        self.assertIn("$50.05", [row.value for row in app.metric])
        app.radio(key="workspace_page").set_value("Portfolio Intelligence").run()
        next(widget for widget in app.number_input if widget.label.startswith("NFLX purchase")).set_value(4.)
        next(widget for widget in app.button if widget.label == "Evaluate hypothetical position").click().run()
        app.radio(key="workspace_page").set_value("Executive Overview").run()
        self.assertIn("$200,000", [row.value for row in app.metric])
        next(box for box in app.checkbox if box.label == "Confirm reset to January defaults").check().run()
        next(button for button in app.button if button.label == "Reset to default").click().run()
        self.assertIn("$250,000", [row.value for row in app.metric])
        app.radio(key="workspace_page").set_value("Market Research").run()
        self.assertTrue(any("Historical analytics unavailable" in warning.value for warning in app.warning))
        self.assertFalse(app.exception)

    @patch("src.research_data.retrieve", side_effect=DataUnavailable("Mock quota notice"))
    @patch("src.research_data.read_snapshot", return_value=None)
    def test_failed_refresh_preserves_case(self, cache, refresh):
        app = AppTest.from_file(str(APP)).run()
        start = app.session_state["workspace_inputs"]
        app.radio(key="workspace_page").set_value("Data & Validation").run()
        refresh.assert_not_called()
        next(box for box in app.checkbox if "provider request" in box.label).check()
        next(button for button in app.button if button.label == "Refresh selected dataset").click().run()
        refresh.assert_called_once_with("NFLX", refresh=True)
        self.assertTrue(any("Existing research and January decision remain" in item.value for item in app.error))
        self.assertEqual(app.session_state["workspace_inputs"], start)
