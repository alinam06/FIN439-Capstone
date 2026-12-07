"""Registry for Copilot's evidence reads and preview-only financial tools."""

from dataclasses import dataclass, fields
from math import floor
from types import SimpleNamespace

from src.decision_tools import maximum_position, preview_decision, reverse_growth
from src.integration import SCENARIO_BOUNDS, OverlayPolicy, ValuationInputs, evaluate_overlay, historical_packet, validate_adjustment
from src.reported_facts import statement_history


@dataclass(frozen=True)
class Parameter:
    label: str
    unit: str
    low: float
    high: float
    source: str
    field: str

    def current(self, evidence, parameter):
        value = evidence[self.source][self.field]
        if parameter in {"wacc", "terminal_growth", "growth_shift"}:
            value = value[parameter]
        return value if self.unit == "USD/share" else value * 100

    def validate(self, value):
        if type(value) not in (int, float) or not self.low <= value <= self.high:
            raise ValueError(f"{self.label} must be between {self.low:g} and {self.high:g} {self.unit}.")
        return value


@dataclass(frozen=True)
class Tool:
    purpose: str
    outputs: str
    sources: tuple[str, ...]
    parameters: tuple[str, ...] = ()
    boundary: str = "Frozen January decision; current case version."
    limitations: str = "Read-only model or reported amounts; no investment authorization."
    can_modify: bool = False


PARAMETERS = {
    "wacc": Parameter("Discount rate", "%", 5., 20., "FORECAST", "valuation_inputs"),
    "terminal_growth": Parameter("Long-run growth", "%", 0., 6., "FORECAST", "valuation_inputs"),
    "growth_shift": Parameter("Annual forecast growth shift", "percentage points", -5., 5., "FORECAST", "valuation_inputs"),
    "purchase_price": Parameter("Assumed purchase price", "USD/share", .01, 100000., "MARKET", "price"),
    "position": Parameter("Proposed purchase weight", "%", 0., 100., "POLICY", "proposed_weight"),
    "loss_budget": Parameter("Additional stress-loss budget", "%", 0., 100., "POLICY", "max_incremental_stress_loss"),
}

REGISTRY = {
    "reported_facts": Tool("Read reported company financial measures.", "Revenue, profitability, cash and balance sheet.", ("SEC-FY", "SEC-TRENDS")),
    "active_valuation": Tool("Read valuation and quote thresholds.", "Operating and severe estimates, quote, hurdle and price in cents.", ("MARKET", "BRIDGE", "POLICY")),
    "investment_requirements": Tool("Read the investment and risk checks.", "Funding, fees, stress loss, eligibility and evidence gaps.", ("POLICY", "PORTFOLIO", "GAPS")),
    "position_limit": Tool("Calculate funded risk-compatible sizing.", "Maximum purchase, funding costs and binding limit.", ("PORTFOLIO", "POLICY")),
    "reverse_valuation": Tool("Solve for the forecast growth needed to meet the upside hurdle.", "Growth shift or infeasible status and highest valid value.", ("BRIDGE", "FORECAST", "POLICY")),
    "market_summary": Tool("Read a separate, authorized market summary.", "Historical return, volatility and drawdown.", ("ALPHA",),
                           boundary="Separate updated research only. Explicit permission is required before sending aggregates to Purdue."),
    "base_preview": Tool("Compare a specified operating or portfolio scenario.", "Value, portfolio losses and eligibility before and after.", ("FORECAST", "BRIDGE", "PORTFOLIO", "POLICY"),
                         tuple(PARAMETERS), limitations="Provide at least one named assumption. Long-run growth must be below WACC, and the purchase plus costs must fit its funding sleeve. Preview only."),
    "preview_stress": Tool("Compare a specified severe deterioration scenario.", "Structural value and stress loss before and after.", ("NETFLIX-CONTENT", "FORECAST", "BRIDGE", "PORTFOLIO"),
                           ("driver", "delta", "unit"), limitations="Requires scenario intent and no active structural comparison. Preview only."),
}
WORKFLOWS = {
    "company": ("reported_facts",), "valuation": ("active_valuation",),
    "portfolio": ("investment_requirements",), "decision": ("active_valuation", "investment_requirements"),
    "reverse_valuation": ("reverse_valuation",), "market": ("market_summary",),
    "preview_stress": ("preview_stress",), "base_preview": ("base_preview",),
}


def tool_prompt(evidence, action):
    packet = evidence["evidence"]
    entries = {}
    for name, spec in REGISTRY.items():
        if name in {"base_preview", "market_summary"}:
            continue  # These are routed locally, never proposed by the provider.
        if name == "preview_stress" and (action != "propose_scenario" or packet["FORECAST"]["active_adjustment"] is not None):
            continue
        entries[name] = {"purpose": spec.purpose, "outputs": spec.outputs, "boundary": spec.boundary,
                         "limitations": spec.limitations, "can_modify": spec.can_modify,
                         "parameters": "empty object"}
        if name == "preview_stress":
            entries[name]["parameters"] = {"required": list(spec.parameters), "unit": "percentage_points",
                                           "delta_bounds": SCENARIO_BOUNDS}
    return entries


def current_case(evidence):
    sources = evidence["evidence"]
    v = ValuationInputs(**sources["FORECAST"]["valuation_inputs"])
    policy = OverlayPolicy(**{field.name: sources["POLICY"][field.name] for field in fields(OverlayPolicy)})
    operating_cash = sources["BRIDGE"]["valuation"]["operating_cash_millions"]
    adjustment = sources["FORECAST"]["active_adjustment"]
    inputs = SimpleNamespace(valuation=v, policy=policy, operating_cash=operating_cash)
    packet = historical_packet(operating_cash, adjustment=adjustment, valuation_inputs=v)
    return SimpleNamespace(inputs=inputs, packet=packet, result=evaluate_overlay(packet, policy))


def base_preview(evidence, values):
    if not values or set(values) - set(PARAMETERS):
        raise ValueError("Specify at least one supported scenario assumption.")
    case = current_case(evidence)
    settings = {key: item.current(evidence["evidence"], key) for key, item in PARAMETERS.items()}
    settings.update({key: PARAMETERS[key].validate(value) for key, value in values.items()})
    assumptions = ValuationInputs(wacc=settings["wacc"] / 100, terminal_growth=settings["terminal_growth"] / 100,
                                  growth_shift=settings["growth_shift"] / 100)
    preview = preview_decision(case, assumptions=assumptions, purchase_price=settings["purchase_price"],
                               position=settings["position"] / 100, loss_budget=settings["loss_budget"] / 100,
                               adjustment=evidence["evidence"]["FORECAST"]["active_adjustment"])
    return {
        "Current base value (USD/share)": case.packet.cases[1].value_per_share,
        "Preview base value (USD/share)": preview.packet.cases[1].value_per_share,
        "Assumed purchase price (USD/share)": preview.price,
        "Preview valuation upside (%)": 100 * preview.result.headroom,
        "Preview proposed purchase (USD)": preview.result.buy_dollars,
        "Additional loss under stress (USD)": -preview.result.stress[-1].incremental_pnl,
        "Allowed additional stress loss (USD)": preview.stress_budget,
        "Eligible investment weight (%)": preview.result.modeled_eligible_weight * 100,
        "Cleared investment weight (%)": preview.result.cleared_weight * 100,
        "Portfolio requirements not met": list(preview.result.portfolio_failures),
    }


def run_financial_tool(request, evidence, action):
    if set(request) != {"case_version", "tool", "arguments"}:
        raise ValueError("A tool request must contain only case_version, tool, and arguments.")
    if request["case_version"] != evidence["case_version"]:
        raise ValueError("This tool request does not match the active financial case.")
    name, args = request["tool"], request["arguments"]
    if not isinstance(name, str) or name not in REGISTRY or name == "market_summary" or not isinstance(args, dict):
        raise ValueError("Unknown financial tool or invalid arguments.")
    if not REGISTRY[name].parameters and args:
        raise ValueError("This read-only financial tool takes no arguments.")
    if name == "base_preview":
        if action != "local_preview":
            raise ValueError("Base previews require a user-specified change.")
        return base_preview(evidence, args)
    if name == "position_limit":
        case = current_case(evidence)
        limit = maximum_position(case.packet, case.inputs.policy)
        return {"Sizing status": "No position passes the modeled limits."} if limit is None else {
            "Maximum risk-compatible purchase (USD)": limit.result.buy_dollars,
            "Maximum starting allocation (%)": limit.start_weight * 100,
            "Funding sale at the limit (USD)": limit.result.funding_sale_dollars,
            "Trading cost at the limit (USD)": limit.result.trading_cost,
            "Sizing constraint": limit.binding,
        }
    if name == "reverse_valuation":
        case = current_case(evidence)
        target = case.packet.price * (1 + case.inputs.policy.minimum_headroom)
        answer = reverse_growth(case, target)
        values = {"Required intrinsic value (USD/share)": answer.target,
                  "Highest tested intrinsic value (USD/share)": answer.ceiling,
                  "Reverse valuation status": "No feasible solution in the tested range" if answer.solution is None else "Feasible"}
        if answer.solution is not None:
            values["Required annual growth shift (percentage points)"] = 100 * answer.solution
        return values
    if name == "preview_stress":
        if action != "propose_scenario" or evidence["evidence"]["FORECAST"]["active_adjustment"] is not None:
            raise ValueError("Stress previews require a scenario question and no active structural comparison.")
        validate_adjustment(args)
        case = current_case(evidence)
        packet = historical_packet(case.inputs.operating_cash, adjustment=args, valuation_inputs=case.inputs.valuation)
        result = evaluate_overlay(packet, case.inputs.policy)
        return {
            "Current structural value (USD/share)": case.packet.cases[-1].value_per_share,
            "Preview structural value (USD/share)": packet.cases[-1].value_per_share,
            "Current added stress loss (USD)": max(-case.result.stress[-1].incremental_pnl, 0),
            "Preview added stress loss (USD)": max(-result.stress[-1].incremental_pnl, 0),
            "Cleared investment weight (%)": result.cleared_weight * 100,
        }
    sources = evidence["evidence"]
    policy, result = sources["POLICY"], sources["PORTFOLIO"]
    valuation = sources["BRIDGE"]["valuation"]
    if name == "reported_facts":
        facts = sources["SEC-FY"]
        amounts = facts["amounts_usd_millions"]
        trend = company_trend(sources)
        latest = trend[-1]
        return {
            "Report period": facts["period"], "Reported revenue (USD millions)": amounts["Revenue"],
            "Reported operating income (USD millions)": amounts["Reported operating income"],
            "Reported operating margin (%)": 100 * amounts["Reported operating income"] / amounts["Revenue"],
            "Operating cash flow (USD millions)": amounts["Operating cash flow"],
            "Operating cash flow margin (%)": 100 * amounts["Operating cash flow"] / amounts["Revenue"],
            "Cash and cash equivalents (USD millions)": amounts["Cash and cash equivalents"],
            "Revenue growth (%)": 100 * latest["Revenue growth"],
            "PP&E capex (USD millions)": latest["PP&E capex"],
            "Operating cash flow less PP&E capex (USD millions)": latest["Operating cash flow less PP&E capex"],
            "Debt carrying value (USD millions)": latest["Debt carrying value"],
        }
    if name == "active_valuation":
        base = valuation["cases"][1]["value_per_share"]
        return {
            "Historical close (USD/share)": valuation["price"], "Base value (USD/share)": base,
            "Low case (USD/share)": valuation["cases"][0]["value_per_share"],
            "High case (USD/share)": valuation["cases"][2]["value_per_share"],
            "Severe deterioration value (USD/share)": valuation["cases"][-1]["value_per_share"],
            "Highest qualifying whole-cent price (USD/share)": floor(base / (1 + policy["minimum_headroom"]) * 100) / 100,
            "Valuation upside (%)": result["headroom"] * 100, "Minimum upside (%)": policy["minimum_headroom"] * 100,
            "Price that would meet the valuation hurdle (USD/share)": base / (1 + policy["minimum_headroom"]),
        }
    if name == "investment_requirements":
        stress = result["stress"][-1]
        weights = {f"{label} {sleeve} (%)": 100 * value
                   for label, key in (("Reference", "reference_weights"), ("Proposed", "proposed_weights"))
                   for sleeve, value in zip(("global equity", "investment-grade bonds", "direct Netflix"), result[key], strict=True)}
        return {
            "Valuation requirement met": result["valuation_passes"],
            "Approved investment (USD)": result["cleared_weight"] * policy["portfolio_value"],
            "Reference stress loss (USD)": -stress["reference_pnl"],
            "Proposed stress loss (USD)": -stress["proposed_pnl"],
            "Stress budget excess (USD)": max(0., -stress["incremental_pnl"] -
                                               policy["max_incremental_stress_loss"] * policy["portfolio_value"]),
            **weights,
            "Valuation upside (%)": result["headroom"] * 100, "Minimum upside (%)": policy["minimum_headroom"] * 100,
            "Proposed NFLX purchase (USD)": result["buy_dollars"], "Funding sale (USD)": result["funding_sale_dollars"],
            "Funding sleeve": policy["funding_sleeve"], "Trade cost (USD)": result["trading_cost"],
            "Additional loss under stress (USD)": max(-result["stress"][-1]["incremental_pnl"], 0),
            "Allowed additional stress loss (USD)": policy["max_incremental_stress_loss"] * policy["portfolio_value"],
            "Portfolio requirements not met": list(result["portfolio_failures"]),
            "Eligible investment weight (%)": result["modeled_eligible_weight"] * 100,
            "Cleared investment weight (%)": result["cleared_weight"] * 100,
            "Evidence gaps": list(result["evidence_gaps"]),
        }


def company_trend(sources):
    amounts = sources["SEC-FY"]["amounts_usd_millions"]
    return statement_history({**amounts, "Operating income": amounts["Reported operating income"]})


def evidence_sources(evidence, names):
    sources = evidence["evidence"]
    out = {}
    for key in dict.fromkeys(key for name in names for key in REGISTRY[name].sources):
        if key == "SEC-TRENDS":
            out[key] = {"source": sources["SEC-FY"]["source"], "locator": "Consolidated financial statements, printed pages 39, 41–42",
                        "period": "FY2023–25; FY2024–25 year-end cash/debt",
                        "USD millions and decimal ratios": company_trend(sources)}
        elif key in sources:
            out[key] = sources[key]
    return out


def read_market_summary(context):
    """Return the Market Research page's calculated aggregates for this window."""
    if not context:
        raise ValueError("The current market research window is unavailable.")
    values, sources = context
    if set(sources) != set(REGISTRY["market_summary"].sources):
        raise ValueError("Market research requires a separately sourced historical comparison.")
    return values, sources
