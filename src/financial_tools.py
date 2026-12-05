"""Read-only calculations for an explicitly allowlisted copilot tool request."""

from dataclasses import fields

from src.integration import OverlayPolicy, ValuationInputs, evaluate_overlay, historical_packet, validate_adjustment

TOOLS = {
    "reported_facts": "FY2025 reported SEC figures and calculated margins. Arguments must be an empty object.",
    "active_valuation": "Current DCF cases, historical close and conditional price threshold. Empty arguments.",
    "investment_requirements": "Current valuation hurdle, funding, downside budget and eligibility. Empty arguments.",
    "preview_stress": "Read-only structural downside preview. Arguments: the adjustment object with driver, delta, and unit.",
}


def run_financial_tool(request, evidence, action):
    if set(request) != {"case_version", "tool", "arguments"}:
        raise ValueError("A tool request must contain only case_version, tool, and arguments.")
    if request["case_version"] != evidence["case_version"]:
        raise ValueError("This tool request does not match the active financial case.")
    name, args = request["tool"], request["arguments"]
    if not isinstance(name, str) or name not in TOOLS or not isinstance(args, dict):
        raise ValueError("Unknown financial tool or invalid arguments.")
    if name != "preview_stress" and args:
        raise ValueError("This read-only financial tool takes no arguments.")

    sources = evidence["evidence"]
    policy, result = sources["POLICY"], sources["PORTFOLIO"]
    valuation = sources["BRIDGE"]["valuation"]
    if name == "reported_facts":
        facts = sources["SEC-FY"]
        amounts = facts["amounts_usd_millions"]
        return {
            "Report period": facts["period"], "Reported revenue (USD millions)": amounts["Revenue"],
            "Reported operating income (USD millions)": amounts["Reported operating income"],
            "Reported operating margin (%)": 100 * amounts["Reported operating income"] / amounts["Revenue"],
            "Operating cash flow (USD millions)": amounts["Operating cash flow"],
            "Operating cash flow margin (%)": 100 * amounts["Operating cash flow"] / amounts["Revenue"],
            "Cash and cash equivalents (USD millions)": amounts["Cash and cash equivalents"],
        }
    if name == "active_valuation":
        base = valuation["cases"][1]["value_per_share"]
        return {
            "Historical close (USD/share)": valuation["price"], "Base value (USD/share)": base,
            "Low case (USD/share)": valuation["cases"][0]["value_per_share"],
            "High case (USD/share)": valuation["cases"][2]["value_per_share"],
            "Valuation upside (%)": result["headroom"] * 100, "Minimum upside (%)": policy["minimum_headroom"] * 100,
            "Price that would meet the valuation hurdle (USD/share)": base / (1 + policy["minimum_headroom"]),
        }
    if name == "investment_requirements":
        return {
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
    if action != "propose_scenario" or sources["FORECAST"]["active_adjustment"] is not None:
        raise ValueError("Stress previews require a scenario question and the January base case.")
    validate_adjustment(args)
    packet = historical_packet(valuation["operating_cash_millions"], adjustment=args,
                               valuation_inputs=ValuationInputs(**sources["FORECAST"]["valuation_inputs"]))
    calculations = evaluate_overlay(packet, OverlayPolicy(**{field.name: policy[field.name] for field in fields(OverlayPolicy)}))
    return {
        "Current structural value (USD/share)": valuation["cases"][-1]["value_per_share"],
        "Preview structural value (USD/share)": packet.cases[-1].value_per_share,
        "Current added stress loss (USD)": max(-result["stress"][-1]["incremental_pnl"], 0),
        "Preview added stress loss (USD)": max(-calculations.stress[-1].incremental_pnl, 0),
        "Cleared investment weight (%)": calculations.cleared_weight * 100,
    }
