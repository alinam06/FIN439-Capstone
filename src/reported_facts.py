"""Presentation facts transcribed from the SEC filing and reconciled to the API cache."""

from src import valuation

FILING = "https://www.sec.gov/Archives/edgar/data/1065280/000106528026000034/nflx-20251231.htm"
FROZEN = {
    "Revenue": valuation.FY25["revenue"],
    "Operating income": valuation.FY25["ebit"],
    "Cash and cash equivalents": valuation.OPENING["cash"],
    "Operating cash flow": valuation.FY25["cfo"],
}
# FY2025 Form 10-K, consolidated statements of operations, printed page 39.
# Prior periods are filing comparatives in USD millions, not Company Facts cache rows.
COMPARATIVES = ((2023, 33723.297, 6954.003), (2024, 39000.966, 10417.614))


def reported_facts(snapshot):
    if snapshot:
        values = {label: fact["usd"] / 1_000_000 for label, fact in snapshot["facts"].items()}
        if values == FROZEN:
            return values, True
    return FROZEN, False


def reported_trend(facts):
    rows = (*COMPARATIVES, (2025, facts["Revenue"], facts["Operating income"]))
    return [{"Year": year, "Revenue ($bn)": revenue / 1_000, "Operating margin": ebit / revenue}
            for year, revenue, ebit in rows]
