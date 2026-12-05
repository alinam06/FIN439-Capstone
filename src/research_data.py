"""Optional private Alpha Vantage and SEC snapshots. Never feed the January engine."""

import argparse
from datetime import UTC, date, datetime
from hashlib import sha256
from http.client import HTTPException
import json
from math import isfinite
import os
import re
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener
from zoneinfo import ZoneInfo

from src.ai_review import _NoRedirect
from src.integration import ANALYSIS_AT
from src.local_settings import ROOT, local_settings

CACHE = ROOT / "private" / "research-data"
SYMBOLS = ("NFLX", "VT", "LQD")
ALPHA_URL = "https://www.alphavantage.co/query"
MONTHLY_FUNCTION = "TIME_SERIES_MONTHLY_ADJUSTED"
SEC_ROOT = "https://data.sec.gov"
CIK = "0001065280"
ACCESSION = "0001065280-26-000034"
PERIOD_START, PERIOD_END = "2025-01-01", "2025-12-31"
TAGS = {
    "Revenue": (("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"), PERIOD_START),
    "Operating income": (("OperatingIncomeLoss",), PERIOD_START),
    "Cash and cash equivalents": (("CashAndCashEquivalentsAtCarryingValue",), None),
    "Operating cash flow": (("NetCashProvidedByUsedInOperatingActivities",), PERIOD_START),
}
SCHEMA = "boilerportfolio-research-data-v1"


class DataUnavailable(ValueError):
    """Provider or snapshot error safe to show without request URLs or bodies."""


def _response(url, headers, label, max_bytes):
    try:
        request = Request(url, headers=headers)
        with build_opener(_NoRedirect()).open(request, timeout=25) as response:
            raw = response.read(max_bytes + 1)
    except HTTPError as error:
        status = error.code
        error.close()
        if status == 429:
            raise DataUnavailable(f"{label} rate limit reached. Wait before trying again.") from None
        if status in (401, 403):
            raise DataUnavailable(f"{label} denied the request. Check access settings.") from None
        raise DataUnavailable(f"{label} returned HTTP {status}.") from None
    except (OSError, HTTPException, ValueError) as error:
        raise DataUnavailable(f"{label} response unavailable ({type(error).__name__}).") from None
    if len(raw) > max_bytes:
        raise DataUnavailable(f"{label} response exceeded the size limit.")
    try:
        parsed = json.loads(raw)
    except (ValueError, RecursionError):
        raise DataUnavailable(f"{label} did not return readable JSON.") from None
    if not isinstance(parsed, dict):
        raise DataUnavailable(f"{label} returned an unexpected response structure.")
    return parsed, sha256(raw).hexdigest()


def parse_monthly(payload, symbol, captured_at):
    """Return closed-month rows, keeping raw close and adjusted close distinct."""
    rows = payload.get("Monthly Adjusted Time Series")
    metadata = payload.get("Meta Data")
    if not rows or not isinstance(rows, dict) or not isinstance(metadata, dict):
        if any(key in payload for key in ("Note", "Information")):
            raise DataUnavailable("Alpha Vantage returned a provider notice. Quota and entitlement are unverified. Do not retry immediately.")
        raise DataUnavailable("Alpha Vantage did not return monthly adjusted bars.")
    time_zones = [value for key, value in metadata.items() if re.fullmatch(r"\d+\. Time Zone", key)]
    if (metadata.get("2. Symbol") != symbol or len(time_zones) != 1
            or time_zones[0] not in ("US/Eastern", "America/New_York")):
        raise DataUnavailable("Alpha Vantage symbol or exchange time zone is incompatible.")
    captured_month = captured_at.astimezone(ZoneInfo("America/New_York")).strftime("%Y-%m")
    result = []
    seen = set()
    try:
        for day, values in sorted(rows.items()):
            if date.fromisoformat(day).isoformat() != day or day[:7] > captured_month or day[:7] in seen:
                raise ValueError
            seen.add(day[:7])
            if day[:7] == captured_month:
                continue
            close = float(values["4. close"])
            adjusted = float(values["5. adjusted close"])
            dividend = float(values["7. dividend amount"])
            if not all(isfinite(x) for x in (close, adjusted, dividend)) or min(close, adjusted) <= 0 or dividend < 0:
                raise ValueError
            result.append({"date": day, "close_usd": close, "adjusted_close_usd": adjusted,
                           "dividend_usd": dividend})
    except (KeyError, TypeError, ValueError, OverflowError):
        raise DataUnavailable("Alpha Vantage returned invalid monthly dates or price fields.") from None
    if not result:
        raise DataUnavailable("No completed months were available in the Alpha Vantage response.")
    return result


def parse_sec(submissions, companyfacts):
    """Join the exact filing accession and annual USD facts to its accepted instant."""
    try:
        if str(submissions["cik"]).zfill(10) != CIK or str(companyfacts["cik"]).zfill(10) != CIK:
            raise ValueError
        recent = submissions["filings"]["recent"]
        index = recent["accessionNumber"].index(ACCESSION)
        accepted = datetime.fromisoformat(recent["acceptanceDateTime"][index])
        if (accepted != ANALYSIS_AT or recent["form"][index] != "10-K"
                or recent["reportDate"][index] != PERIOD_END or recent["filingDate"][index] != "2026-01-23"):
            raise ValueError
        gaap = companyfacts["facts"]["us-gaap"]
        facts = {}
        for label, (tags, start) in TAGS.items():
            candidates = [(tag, row["val"]) for tag in tags
                          for row in gaap.get(tag, {}).get("units", {}).get("USD", ())
                          if row.get("accn") == ACCESSION and row.get("form") == "10-K"
                          and row.get("filed") == "2026-01-23" and row.get("end") == PERIOD_END
                          and row.get("start") == start]
            if not candidates:
                raise ValueError
            tag, value = candidates[0]
            if any(type(item) not in (int, float) or not isfinite(item) or item != value
                   for _, item in candidates):
                raise ValueError
            facts[label] = {"tag": tag, "period_start": start, "period_end": PERIOD_END, "usd": value}
    except (AttributeError, KeyError, IndexError, TypeError, ValueError, OverflowError):
        raise DataUnavailable("SEC accession, acceptance time, or exact filing facts could not be verified.") from None
    return {"accession": ACCESSION, "accepted_at": accepted.isoformat(), "facts": facts}


def cache_path(dataset, cache_dir=CACHE):
    if dataset not in ("sec-nflx", *SYMBOLS):
        raise ValueError("Unknown research dataset.")
    return cache_dir / f"{dataset}.json"


def read_snapshot(dataset, cache_dir=CACHE):
    path = cache_path(dataset, cache_dir)
    try:
        snapshot = json.loads(path.read_text(encoding="utf-8"))
        if snapshot["schema"] != SCHEMA or snapshot["dataset"] != dataset:
            raise ValueError
        captured = datetime.fromisoformat(snapshot["retrieved_at"])
        if captured.utcoffset() is None:
            raise ValueError
        if dataset == "sec-nflx":
            if snapshot["accession"] != ACCESSION or datetime.fromisoformat(snapshot["accepted_at"]) != ANALYSIS_AT:
                raise ValueError
            for label, (tags, start) in TAGS.items():
                fact = snapshot["facts"][label]
                if (fact["tag"] not in tags or fact["period_start"] != start or fact["period_end"] != PERIOD_END
                        or type(fact["usd"]) not in (int, float) or not isfinite(fact["usd"])):
                    raise ValueError
        elif (not snapshot["months"] or snapshot["months"] != parse_monthly(
                {"Meta Data": {"2. Symbol": dataset, "4. Time Zone": "US/Eastern"},
                 "Monthly Adjusted Time Series": {
                     row["date"]: {"4. close": row["close_usd"], "5. adjusted close": row["adjusted_close_usd"],
                                   "7. dividend amount": row["dividend_usd"]} for row in snapshot["months"]}},
                dataset, captured)):
            raise ValueError
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError):
        raise DataUnavailable("Private research snapshot is unreadable or incompatible. Use --refresh to request a replacement.") from None
    return snapshot


def _save(dataset, snapshot, cache_dir):
    path = cache_path(dataset, cache_dir)
    pending = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
            pending = stream.name
            json.dump(snapshot, stream, indent=2, allow_nan=False)
            stream.write("\n")
        os.replace(pending, path)
    finally:
        if pending and os.path.exists(pending):
            os.unlink(pending)


def retrieve(dataset, *, refresh=False, cache_dir=CACHE):
    """Use the private cache unless the user explicitly requests a fresh snapshot."""
    if not refresh:
        cached = read_snapshot(dataset, cache_dir)
        if cached is not None:
            return cached, True

    if dataset == "sec-nflx":
        user_agent = local_settings(("SEC_USER_AGENT",))["SEC_USER_AGENT"]
        if not re.search(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b", user_agent):
            raise DataUnavailable("Set SEC_USER_AGENT to your application name and contact email.")
        headers = {"User-Agent": user_agent, "Accept": "application/json"}
        sub_url = f"{SEC_ROOT}/submissions/CIK{CIK}.json"
        facts_url = f"{SEC_ROOT}/api/xbrl/companyfacts/CIK{CIK}.json"
        submissions, sub_digest = _response(sub_url, headers, "SEC submissions", 5_000_000)
        facts, fact_digest = _response(facts_url, headers, "SEC Company Facts", 12_000_000)
        snapshot = {"provider": "SEC EDGAR", "sources": [sub_url, facts_url],
                    "payload_sha256": [sub_digest, fact_digest], **parse_sec(submissions, facts)}
    else:
        cache_path(dataset, cache_dir)
        settings = local_settings(("ALPHAVANTAGE_API_KEY", "ALPHA_VANTAGE_API_KEY"))
        key = settings["ALPHAVANTAGE_API_KEY"] or settings["ALPHA_VANTAGE_API_KEY"]
        if not key or " " in key:
            raise DataUnavailable("Set ALPHAVANTAGE_API_KEY to the private key without whitespace.")
        params = urlencode({"function": MONTHLY_FUNCTION, "symbol": dataset, "apikey": key})
        payload, digest = _response(ALPHA_URL + "?" + params, {"Accept": "application/json"}, "Alpha Vantage", 2_000_000)
        captured = datetime.now(UTC)
        snapshot = {"provider": "Alpha Vantage", "source": ALPHA_URL, "function": MONTHLY_FUNCTION,
                    "retrieved_at": captured.isoformat(), "payload_sha256": digest,
                    "months": parse_monthly(payload, dataset, captured)}
    snapshot.setdefault("retrieved_at", datetime.now(UTC).isoformat())
    snapshot.update(schema=SCHEMA, dataset=dataset)
    _save(dataset, snapshot, cache_dir)
    return snapshot, False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=(*SYMBOLS, "sec-nflx"))
    parser.add_argument("--refresh", action="store_true", help="Explicitly request a new snapshot.")
    args = parser.parse_args()
    try:
        snapshot, cached = retrieve(args.dataset, refresh=args.refresh)
    except (OSError, ValueError) as error:
        message = str(error) if isinstance(error, DataUnavailable) else "Local settings or storage could not be used."
        print(f"Research data unavailable. {message}")
        print("The January financial case and any existing private snapshot are preserved.")
        return 1
    label = "private cache" if cached else "retrieved and saved privately"
    if args.dataset == "sec-nflx":
        print(f"SEC EDGAR: {label}; {snapshot['accession']}; {len(snapshot['facts'])} annual USD facts.")
    else:
        months = snapshot["months"]
        print(f"Alpha Vantage {args.dataset}: {label}; {len(months)} completed monthly bars; "
              f"{months[0]['date']} through {months[-1]['date']} (later retrieval vintage).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
