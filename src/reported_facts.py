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


# FY2025 Form 10-K, printed pages 41–42. USD millions after dividing printed
# USD thousands by 1,000. Capex is shown as a positive PP&E cash outflow.
CASH_FLOW = {2023: (7274.301, 348.552), 2024: (7361.364, 439.538), 2025: (10149.273, 688.220)}
BALANCE_SHEET = {2024: (7804.733, 1784.453, 13798.351), 2025: (9033.681, 998.865, 13463.971)}


def statement_history(facts):
    rows = []
    prior_revenue = None
    for year, revenue, ebit in (*COMPARATIVES, (2025, facts["Revenue"], facts["Operating income"])):
        cfo, capex = CASH_FLOW[year]
        cash, short, long = BALANCE_SHEET.get(year, (None, None, None))
        if year == 2025:
            cash, cfo = facts["Cash and cash equivalents"], facts["Operating cash flow"]
        rows.append({"Year": year, "Revenue": revenue, "Revenue growth": (
            revenue / prior_revenue - 1 if prior_revenue else None),
            "Operating income": ebit, "Operating margin": ebit / revenue,
            "Operating cash flow": cfo, "Operating cash flow margin": cfo / revenue,
            "PP&E capex": capex, "Operating cash flow less PP&E capex": cfo - capex,
            "Cash and cash equivalents": cash, "Debt carrying value": short + long if short is not None else None})
        prior_revenue = revenue
    return rows
