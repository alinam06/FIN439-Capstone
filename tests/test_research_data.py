"""Synthetic provider payloads only. No network or licensed prices in tests."""

from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import URLError

from streamlit.testing.v1 import AppTest

from src import research_data as data
from src.integration import DEMO_POLICY, evaluate_overlay, historical_packet


def monthly_fixture(symbol="NFLX"):
    return {
        "Meta Data": {"2. Symbol": symbol, "4. Time Zone": "US/Eastern"},
        "Monthly Adjusted Time Series": {
            "2026-11-30": {"4. close": "10.00", "5. adjusted close": "9.00", "7. dividend amount": "0.20"},
            "2026-12-01": {"4. close": "11.00", "5. adjusted close": "10.00", "7. dividend amount": "0.00"},
        },
    }


def sec_fixture():
    submissions = {
        "cik": data.CIK,
        "filings": {"recent": {
            "accessionNumber": [data.ACCESSION], "acceptanceDateTime": ["2026-01-23T21:06:33Z"],
            "reportDate": [data.PERIOD_END], "filingDate": ["2026-01-23"], "form": ["10-K"],
        }},
    }
    facts = {"cik": int(data.CIK), "facts": {"us-gaap": {
        tags[0]: {"units": {"USD": [
            {"accn": data.ACCESSION, "end": data.PERIOD_END, "start": start,
             "form": "10-K", "filed": "2026-01-23", "val": 10_000},
            {"accn": "9999999999-26-999999", "end": data.PERIOD_END, "start": start,
             "form": "10-K", "filed": "2027-01-23", "val": 1_000_000},
        ]}} for tags, start in data.TAGS.values()
    }}}
    return submissions, facts


class ResearchDataTests(unittest.TestCase):
    def test_price_bases_and_partial_month(self):
        rows = data.parse_monthly(monthly_fixture(), "NFLX", datetime(2026, 12, 5, tzinfo=UTC))
        self.assertEqual(rows, [{"date": "2026-11-30", "close_usd": 10, "adjusted_close_usd": 9,
                                "dividend_usd": .20}])
        with self.assertRaises(data.DataUnavailable):
            data.parse_monthly(monthly_fixture("LQD"), "NFLX", datetime(2026, 12, 5, tzinfo=UTC))
        invalid = monthly_fixture()
        invalid["Monthly Adjusted Time Series"]["2026-11-30"]["5. adjusted close"] = "nan"
        with self.assertRaises(data.DataUnavailable):
            data.parse_monthly(invalid, "NFLX", datetime(2026, 12, 5, tzinfo=UTC))

    def test_sec_exact_accession_and_conflicts(self):
        submissions, facts = sec_fixture()
        snapshot = data.parse_sec(submissions, facts)
        self.assertEqual(snapshot["accession"], data.ACCESSION)
        self.assertTrue(all(item["usd"] == 10_000 for item in snapshot["facts"].values()))
        facts["facts"]["us-gaap"]["Revenues"]["units"]["USD"].append({
            "accn": data.ACCESSION, "end": data.PERIOD_END, "start": data.PERIOD_START, "val": 20_000,
            "form": "10-K", "filed": "2026-01-23",
        })
        with self.assertRaises(data.DataUnavailable):
            data.parse_sec(submissions, facts)
        submissions, facts = sec_fixture()
        submissions["filings"]["recent"]["acceptanceDateTime"] = ["2026-01-23T21:06:34Z"]
        with self.assertRaises(data.DataUnavailable):
            data.parse_sec(submissions, facts)

    @patch("src.research_data.local_settings", return_value={"ALPHAVANTAGE_API_KEY": "fixture-key"})
    @patch("src.research_data._response")
    def test_single_request_cache_and_failed_refresh(self, request, settings):
        request.return_value = monthly_fixture(), "mocked-digest"
        with TemporaryDirectory() as tmp:
            cache = Path(tmp)
            first, cached = data.retrieve("NFLX", cache_dir=cache)
            self.assertFalse(cached)
            request.assert_called_once()
            path = data.cache_path("NFLX", cache)
            self.assertNotIn("fixture-key", path.read_text(encoding="utf-8"))
            self.assertEqual(data.retrieve("NFLX", cache_dir=cache), (first, True))
            request.assert_called_once()
            request.return_value = {"Information": "fixture provider notice"}, "mocked-digest"
            with self.assertRaisesRegex(data.DataUnavailable, "provider notice"):
                data.retrieve("NFLX", cache_dir=cache, refresh=True)
            self.assertEqual(request.call_count, 2)
            self.assertEqual(data.retrieve("NFLX", cache_dir=cache), (first, True))

    @patch("src.research_data.local_settings", return_value={"SEC_USER_AGENT": "Course fixture student@example.com"})
    @patch("src.research_data._response")
    def test_sec_uses_distinct_requests_and_caches(self, request, settings):
        submissions, facts = sec_fixture()
        request.side_effect = [(submissions, "mocked-submissions"), (facts, "mocked-facts")]
        with TemporaryDirectory() as tmp:
            cache = Path(tmp)
            first, cached = data.retrieve("sec-nflx", cache_dir=cache)
            self.assertFalse(cached)
            self.assertEqual(data.retrieve("sec-nflx", cache_dir=cache), (first, True))
            urls = [call.args[0] for call in request.call_args_list]
            self.assertEqual(len(urls), 2)
            self.assertEqual(len(set(urls)), 2)
            self.assertNotIn("student@example.com", data.cache_path("sec-nflx", cache).read_text())

    @patch("src.research_data.build_opener")
    def test_network_exception_message_does_not_echo_secret(self, opener):
        opener.return_value.open.side_effect = URLError("fixture secret in lower-level exception")
        with self.assertRaises(data.DataUnavailable) as caught:
            data._response(data.ALPHA_URL, {}, "Alpha Vantage", 100)
        self.assertNotIn("fixture secret", str(caught.exception))


class OptionalDataAppTests(unittest.TestCase):
    @patch("src.research_data._response", side_effect=AssertionError("App attempted a live research request"))
    @patch("src.research_data.read_snapshot")
    def test_cached_and_unavailable_data_never_change_financial_result(self, snapshots, network):
        months = data.parse_monthly(monthly_fixture(), "NFLX", datetime(2026, 12, 5, tzinfo=UTC))
        def private_snapshot(dataset):
            if dataset == "NFLX":
                return {"months": months, "retrieved_at": "2026-12-05T00:00:00+00:00"}
            if dataset == "VT":
                raise data.DataUnavailable("fixture")
            return None
        snapshots.side_effect = private_snapshot
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run()
        app.radio(key="workspace_page").set_value("Data & Validation").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("VT: private snapshot" in item.value for item in app.warning))
        baseline = evaluate_overlay(historical_packet(), DEMO_POLICY)
        exported = next(button for button in app.get("download_button")
                        if button.proto.label == "Download financial case snapshot")
        self.assertTrue(exported.proto.url)
        self.assertAlmostEqual(baseline.stress[-1].incremental_pnl, -183613.40033698693)
        app.radio(key="workspace_page").set_value("Executive Overview").run()
        self.assertTrue(any("Approved weight 0.00%" in item.value for item in app.markdown))
        network.assert_not_called()
