"""Provider provenance summaries from explicit session events and private cache metadata."""

from datetime import datetime
import os
from zoneinfo import ZoneInfo

from src import research_data
from src.local_settings import local_settings

SOURCES = {
    "Purdue GenAI Studio": "https://docs.rcac.purdue.edu/services/genai/api/",
    "Alpha Vantage": "https://www.alphavantage.co/documentation/#monthlyadj",
    "SEC EDGAR": "https://www.sec.gov/Archives/edgar/data/1065280/000106528026000034/0001065280-26-000034-index.htm",
}
ET = ZoneInfo("America/New_York")


def monthly_coverage_status(last_date, now=None):
    now = now or datetime.now(ET)
    month = now.astimezone(ET).date().replace(day=1)
    last = datetime.fromisoformat(last_date).date()
    gap = (month.year - last.year) * 12 + month.month - last.month
    return "Stale for current monthly coverage" if gap > 1 else "Latest completed month cached"


def load_provider_snapshots():
    snapshots, invalid = {}, set()
    for dataset in (*research_data.SYMBOLS, "sec-nflx"):
        try:
            snapshots[dataset] = research_data.read_snapshot(dataset)
        except research_data.DataUnavailable:
            snapshots[dataset] = None
            invalid.add(dataset)
    return snapshots, invalid


def status_rows(records=(), model_list_at=None, *, snapshots=None):
    try:
        settings = local_settings(("ALPHAVANTAGE_API_KEY", "ALPHA_VANTAGE_API_KEY", "SEC_USER_AGENT"))
    except (OSError, ValueError):
        settings = {}
    completions = [record.recorded_at_utc for record in records if record.route == "purdue_api"]
    purdue = ("Session completion received" if completions else "Session authenticated model list received"
              if model_list_at else "Stage 3B live check documented; this session unverified")
    if snapshots is None:
        snapshots, _ = load_provider_snapshots()
    prices = [snapshots[ticker] for ticker in research_data.SYMBOLS if snapshots[ticker]]
    if prices:
        aligned = f"{len(prices)}/3 local snapshots"
        latest = max(row["retrieved_at"] for row in prices)
        price_status = (f"{aligned} · one or more stale" if any(
            monthly_coverage_status(row["months"][-1]["date"]).startswith("Stale") for row in prices)
                        else f"{aligned} · completed-month coverage")
    else:
        latest, price_status = "—", "Private monthly data unavailable"
    sec = snapshots["sec-nflx"]
    values = [
        (bool(os.getenv("GENAI_API_KEY", "").strip()), purdue, max(completions) if completions else (model_list_at or "—"),
         "Qualitative research and scenario proposals"),
        (bool(settings.get("ALPHAVANTAGE_API_KEY") or settings.get("ALPHA_VANTAGE_API_KEY")), price_status, latest,
         "Later-vintage adjusted returns, drawdowns, covariance and portfolio paths"),
        (bool(settings.get("SEC_USER_AGENT")), "Cached reported FY2025 facts" if sec else "Frozen filing fallback",
         sec["retrieved_at"] if sec else "—", "Reported amounts and margins; January valuation uses frozen inputs"),
    ]
    return [{"Provider": provider, "Configuration": "Present" if configured else "Missing",
             "Evidence status": status, "Latest local event UTC": at, "Used for": use, "Source": link}
            for (provider, link), (configured, status, at, use) in zip(SOURCES.items(), values, strict=True)]
