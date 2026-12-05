"""Local Streamlit application for the Netflix demonstration."""

from dataclasses import asdict, replace
import json

import streamlit as st

from src.ai_review import prepare_evidence_packet
from src.integration import DEMO_POLICY, benchmark_annual_metrics, case_assumptions, evaluate_overlay, historical_packet
from src.review_view import research_copilot
from src.research_data import DataUnavailable, SYMBOLS, read_snapshot
from src.valuation import BASE, OPENING, SHARES


def policy_inputs():
    with st.form("overlay"):
        position = st.number_input("NFLX purchase (% of starting portfolio)", 0.0, 60.0, 5.0)
        headroom = st.number_input("Minimum base valuation headroom (%)", 0.0, 100.0, 15.0)
        cap = st.number_input("Maximum direct NFLX weight (%)", 0.0, 100.0, 8.0)
        bonds = st.number_input("Minimum investment-grade bond weight (%)", 0.0, 100.0, 35.0)
        liquidity = st.number_input("Proposed liquidity reserve (%)", 0.0, 100.0, 5.0)
        objective = st.number_input("Aspirational annual net return objective (%)", 0.0, 100.0, 7.0)
        stress_limit = st.number_input("Maximum incremental structural stress loss (%)", 0.0, 100.0, 2.0)
        fee = st.number_input("One-time trading cost per side (bp)", 0.0, 1000.0, 10.0)
        equity_shock = st.number_input("Instantaneous global equity shock (%)", -100.0, 100.0, -10.0)
        bond_shock = st.number_input("Instantaneous IG bond shock (%)", -100.0, 100.0, 0.0)
        reserve = st.number_input("Operating cash excluded from equity bridge (USD millions)",
                                  0.0, OPENING["cash"], BASE.minimum_cash)
        st.form_submit_button("Evaluate hypothetical position")
    policy = replace(DEMO_POLICY, proposed_weight=position / 100, minimum_headroom=headroom / 100,
                     max_direct_weight=cap / 100, min_bond_weight=bonds / 100,
                     liquidity_reserve=liquidity / 100, annual_net_objective=objective / 100,
                     max_incremental_stress_loss=stress_limit / 100, trading_cost_rate=fee / 10_000,
                     equity_shock=equity_shock / 100, bond_shock=bond_shock / 100)
    return policy, reserve


def financial_results(packet, policy, result, adjustment, baseline_packet, baseline_result):
    st.header("Netflix valuation")
    st.write(f"Post-filing boundary {packet.analysis_at.isoformat()}. "
             f"Earlier regular close ${packet.price:.2f} at {packet.price_at.isoformat()}.")
    st.write("USD per post-split share. Standalone cash flows exclude the historical WBD transaction.")
    st.table([{"Case": case.name, "Selected cash exclusion": f"${case.value_per_share:.2f}",
               "All-cash bridge": f"${case.all_cash_value_per_share:.2f}"} for case in packet.cases])
    st.write(f"Base headroom {result.headroom:.2%}. Valuation screen "
             f"{'passes' if result.valuation_passes else 'blocks'}.")
    if adjustment is not None:
        previous, current = baseline_packet.cases[-1], packet.cases[-1]
        before, after = baseline_result.stress[-1], result.stress[-1]
        st.write(f"Approved structural sensitivity — value moved from ${previous.value_per_share:.2f} "
                 f"to ${current.value_per_share:.2f} per share. Incremental portfolio P&L moved from "
                 f"${before.incremental_pnl:,.2f} to ${after.incremental_pnl:,.2f}. Base eligibility uses the unchanged base DCF.")

    st.header("Funded portfolio stress")
    _, net, vol = benchmark_annual_metrics()
    st.write(f"${policy.portfolio_value:,.0f} illustrative 60/40 reference, five-year horizon. "
             f"Annual net objective {policy.annual_net_objective:.2%}. The legacy classroom 60/40 assumptions "
             f"imply {net:.2%} annual net return after the 15 bp recurring classroom expense and {vol:.2%} annual volatility. "
             "Annual NFLX overlay estimates are unavailable.")
    st.write(f"The {policy.liquidity_reserve:.2%} proposed reserve requires evidenced eligible holdings or a "
             "separately funded policy redesign. The reference has no dedicated cash sleeve. Indirect NFLX exposure is unverified.")
    st.table([{"Sleeve": sleeve, "Reference": f"{old:.2%}", "Proposed after costs": f"{new:.2%}"}
              for sleeve, old, new in zip(("Global equity", "IG bonds", "Direct NFLX"),
                                          result.reference_weights, result.proposed_weights, strict=True)])
    st.write(f"Global equity sale ${result.funding_sale_dollars:,.2f}. "
             f"NFLX buy ${result.buy_dollars:,.2f}. One-time cost ${result.trading_cost:,.2f}.")
    st.caption(f"Instantaneous repricing. Global equities {policy.equity_shock:+.1%}, "
               f"IG bonds {policy.bond_shock:+.1%} in every scenario. "
               "P&L includes displaced equity exposure and one-time trading costs.")
    st.table([{"Scenario": case.scenario, "NFLX repricing": f"{case.nflx_repricing:.2%}",
               "Reference P&L": f"${case.reference_pnl:,.2f}", "Proposed P&L": f"${case.proposed_pnl:,.2f}",
               "Incremental P&L": f"${case.incremental_pnl:,.2f}"} for case in result.stress])
    st.write(f"Structural incremental loss is {-result.stress[-1].incremental_pnl / policy.portfolio_value:.2%} "
             f"of initial NAV versus a {policy.max_incremental_stress_loss:.2%} limit.")
    with st.expander("Case assumptions and versions"):
        st.write(packet.source_version, packet.model_version, packet.validation_status)
        st.write(f"Diluted proxy: {SHARES:,.6f} million post-split shares.")
        st.json({name: asdict(assumptions) for name, assumptions in case_assumptions(adjustment).items()})


def committee_status(packet, policy, result, ai_ready):
    st.header("Committee review")
    disposition = "Hold at zero direct exposure" if result.cleared_weight == 0 else "Review cleared weight"
    st.write(f"Deterministic investment action preview — {disposition}.")
    st.write(f"Modeled eligible direct weight {result.modeled_eligible_weight:.2%}. "
             f"Cleared weight {result.cleared_weight:.2%}. Live authorization ${0:,.0f}.")
    if not result.valuation_passes:
        st.markdown("- Base valuation headroom is below the hurdle.")
    for reason in (*result.portfolio_failures, *result.evidence_gaps):
        st.markdown(f"- {reason}")
    with st.expander("What would reopen position review?", expanded=True):
        if not result.valuation_passes:
            base = next(case.value_per_share for case in packet.cases if case.name == "base")
            hurdle_price = base / (1 + policy.minimum_headroom)
            st.write(f"Valuation. At the current modeled base value and hurdle, a comparable price of "
                     f"${hurdle_price:.2f} or lower would meet the screen. Re-run with verified price "
                     "and disclosure timing before reconsidering.")
        if "Incremental structural stress loss budget" in result.portfolio_failures:
            loss = -result.stress[-1].incremental_pnl
            limit = policy.max_incremental_stress_loss * policy.portfolio_value
            st.write(f"Downside. The hypothetical position adds ${loss:,.0f} of structural loss against "
                     f"a ${limit:,.0f} budget. Test a smaller purchase or another defensible funding "
                     "plan under the approved stress assumptions.")
        if "Direct issuer concentration cap" in result.portfolio_failures:
            st.write("Concentration. Reduce the proposed weight to the approved direct cap and verify look-through exposure.")
        if "Investment-grade bond floor" in result.portfolio_failures:
            st.write("Bond floor. Verify eligible bond holdings and reconcile the allocation with the approved floor.")
        st.write("Implementation. Verify eligible reserve assets, dated look-through, and execution costs and capacity. "
                 "Resolve the standalone transaction scope and have the analyst approve the mandate.")
    ai_status = "Current challenges have recorded analyst dispositions." if ai_ready else "Pending or unresolved. System approval is blocked."
    st.write(f"AI review — {ai_status}")
    st.write("System-use recommendation — pending committee validation and analyst judgment.")
    with st.expander("System-use decision criteria"):
        st.markdown(
            "- **APPROVE** when current AI challenges, independent reproduction, validation, and intended-use limits are verified.\n"
            "- **REVISE** when a material, repairable model or evidence weakness is identified.\n"
            "- **DEFER** when review, source verification, or reproducibility evidence is pending.\n"
            "- **REJECT** when material contradictions or control failures make the intended use unreliable."
        )


def private_research_view():
    with st.expander("Optional research data"):
        st.caption("Local snapshots only. Later price retrievals are separate from the January decision and the Purdue evidence packet.")
        prices = []
        for symbol in SYMBOLS:
            try:
                snapshot = read_snapshot(symbol)
            except DataUnavailable:
                st.warning(f"{symbol}: private price snapshot is incompatible.")
                continue
            if snapshot is not None:
                months = snapshot["months"]
                prices.append({"Symbol": symbol, "Completed months": len(months), "First bar": months[0]["date"],
                               "Last bar": months[-1]["date"], "Retrieval vintage": snapshot["retrieved_at"]})
        if prices:
            st.table(prices)
        else:
            st.caption("No local Alpha Vantage price snapshots available.")
        try:
            sec = read_snapshot("sec-nflx")
        except DataUnavailable:
            st.warning("Private SEC research snapshot is incompatible.")
        else:
            if sec is None:
                st.caption("No local SEC facts snapshot available.")
            else:
                st.caption(f"SEC accession {sec['accession']} · Accepted {sec['accepted_at']}")
                st.table([{"FY2025 fact": label, "USD millions": round(fact["usd"] / 1_000_000, 3)}
                          for label, fact in sec["facts"].items()])


def main():
    st.set_page_config(page_title="BoilerPortfolio")
    st.title("BoilerPortfolio — AI Investment Intelligence")
    st.caption("Historical Netflix research case · Illustrative portfolio · Education only")
    policy, reserve = policy_inputs()
    try:
        baseline_packet = historical_packet(reserve)
        baseline_result = evaluate_overlay(baseline_packet, policy)
        evidence = prepare_evidence_packet(baseline_packet, policy, baseline_result)
        baseline_version = evidence["case_version"]
        active = st.session_state.get("approved_scenario")
        if active and active["parent"] != baseline_version:
            del st.session_state["approved_scenario"]
            active = None
        adjustment = active["adjustment"] if active else None
        if active and st.button("Return to the historical base case"):
            del st.session_state["approved_scenario"]
            st.rerun()
        packet, result = baseline_packet, baseline_result
        if adjustment is not None:
            packet = historical_packet(reserve, adjustment=adjustment)
            result = evaluate_overlay(packet, policy)
            evidence = prepare_evidence_packet(packet, policy, result, adjustment)
    except (ValueError, ArithmeticError) as error:
        st.session_state.pop("approved_scenario", None)
        st.error(f"Evaluation blocked. {error}")
        return
    financial_results(packet, policy, result, adjustment, baseline_packet, baseline_result)
    ai_ready = research_copilot(evidence, baseline_version, policy)
    committee_status(packet, policy, result, ai_ready)
    snapshot = {"schema": "boilerportfolio-case-snapshot-v1", "base_case_version": baseline_version,
                "active_case": evidence}
    st.download_button("Download financial case snapshot", json.dumps(snapshot, indent=2, ensure_ascii=False),
                       "boilerportfolio.financial-case.json", "application/json")
    st.caption("Snapshot contains the case inputs and outputs. AI review records are exported separately.")
    private_research_view()


if __name__ == "__main__":
    main()
