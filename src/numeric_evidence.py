"""Typed numerical claims tied to a selected financial metric and source."""

from decimal import Decimal
from math import isfinite
import re

UNITS = {
    "USD": ("currency", 1), "USD thousands": ("currency", 1000),
    "USD millions": ("currency", 1000000), "USD billions": ("currency", 1000000000),
    "USD/share": ("per_share", 1), "percentage points": ("rate_change", 1), "%": ("rate", 100), "bp": ("rate", 1), "fraction": ("rate", 10000),
}
RESULT_UNIT = re.compile(r"\s\((USD(?: millions|/share)?|%|percentage points)\)$")


def metric_catalog(workflow, results, sources):
    catalog = {}
    for label, value in results.items():
        match = RESULT_UNIT.search(label)
        if type(value) not in (float, int) or not match:
            continue
        if workflow == "market":
            source, classification = "ALPHA", "Historical calculation"
        elif "SEC-FY" in sources and (workflow == "company" or label.startswith((
                "Reported ", "Operating cash flow", "Cash and cash equivalents", "Revenue growth", "PP&E", "Debt carrying"))):
            if label.startswith(("Reported operating margin", "Operating cash flow margin")):
                source, classification = "SEC-FY", "Calculated from reported inputs"
            elif label.startswith(("Revenue growth", "Operating cash flow less", "Debt carrying")):
                source, classification = "SEC-TRENDS", "Calculated from reported inputs"
            elif label.startswith("PP&E"):
                source, classification = "SEC-TRENDS", "Reported financial fact"
            else:
                source, classification = "SEC-FY", "Reported financial fact"
        elif label.startswith("Historical close"):
            source, classification = "MARKET", "Observed market reference"
        elif workflow in {"base_preview", "preview_stress", "reverse_valuation"}:
            source, classification = "FORECAST", "Model scenario calculation"
        elif label.startswith(("Minimum upside", "Allowed additional stress loss")):
            source, classification = "POLICY", "Policy assumption or derived limit"
        elif (label.startswith(("Base value", "Low case", "High case", "Severe deterioration", "Highest qualifying", "Price that would meet")) or
              label.startswith("Valuation upside") and "BRIDGE" in sources):
            source, classification = "BRIDGE", "Model calculation"
        else:
            source, classification = "PORTFOLIO", "Model calculation"
        if source in sources:
            catalog[label] = {"value": value, "unit": match[1], "source": source, "class": classification}
    return catalog


def verify_numeric_claims(claims, catalog, source_ids, case_version):
    """Check the claimed value after unit conversion at its declared precision."""
    if not isinstance(claims, list) or len(claims) > 8:
        raise ValueError("Use at most eight structured numerical claims.")
    verified, used = [], set()
    for claim in claims:
        if not isinstance(claim, dict) or set(claim) != {"metric", "source", "value", "unit", "decimals"}:
            raise ValueError("A numerical claim needs an exact metric, source, value, unit and decimal precision.")
        key, source, value, unit, decimals = (claim[name] for name in ("metric", "source", "value", "unit", "decimals"))
        if not isinstance(key, str) or key not in catalog or key in used:
            raise ValueError("A numerical claim must identify a unique supporting financial metric.")
        measured = catalog[key]
        if source != measured["source"] or source not in source_ids:
            raise ValueError("A numerical claim cited the wrong source for that financial metric.")
        if (type(value) not in (float, int) or abs(value) > 10**16 or not isfinite(value) or type(decimals) is not int or
                not 0 <= decimals <= 8 or not isinstance(unit, str) or unit not in UNITS):
            raise ValueError("A numerical claim has an invalid quantity, unit or precision.")
        category, factor = UNITS[unit]
        expected_category, expected_factor = UNITS[measured["unit"]]
        if category != expected_category:
            raise ValueError("A numerical claim uses units incompatible with its financial metric.")
        exact = Decimal(str(measured["value"])) * expected_factor / factor
        reported = Decimal(str(value))
        increment = Decimal(1).scaleb(-decimals)
        if reported % increment or abs(exact - reported) > increment / 2:
            raise ValueError("A numerical claim does not reconcile to its cited financial metric at the stated precision.")
        if reported == 0 and exact != 0:
            raise ValueError("A numerical claim rounds away a nonzero financial value. Use finer precision.")
        used.add(key)
        verified.append({"metric": key, "claim": f"{value:,.{decimals}f} {unit}", "source": source,
                         "class": measured["class"], "unit": measured["unit"], "value": measured["value"],
                         "case_version": case_version})
    return verified
