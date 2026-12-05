"""Minimal Streamlit entry point for the Stage 2 financial workflow."""

from dataclasses import asdict

import streamlit as st

from src.integration import OverlayPolicy, benchmark_annual_metrics, evaluate_overlay, historical_packet
from src.valuation import CASES, OPENING, SHARES


def main():
    st.set_page_config(page_title="BoilerPortfolio")
    st.title("BoilerPortfolio — AI Investment Intelligence")
    st.caption("Stage 2 · Historical standalone Netflix case · Education only")
    with st.form("overlay"):
        position = st.number_input("NFLX purchase (% of starting portfolio)", 0.0, 60.0, 5.0)
        headroom = st.number_input("Minimum base valuation headroom (%)", 0.0, 100.0, 15.0)
        cap = st.number_input("Maximum direct NFLX weight (%)", 0.0, 100.0, 8.0)
        bonds = st.number_input("Minimum investment-grade bond weight (%)", 0.0, 100.0, 25.0)
        stress_limit = st.number_input("Maximum structural stress loss (%)", 0.0, 100.0, 15.0)
        fee = st.number_input("Trading cost on gross traded dollars (bp)", 0.0, 1000.0, 10.0)
        reserve = st.number_input("Operating cash excluded from equity bridge (USD millions)",
                                  0.0, OPENING["cash"], CASES["base"].minimum_cash)
        st.form_submit_button("Evaluate hypothetical position")
    policy = OverlayPolicy(proposed_weight=position / 100, minimum_headroom=headroom / 100,
                           max_direct_weight=cap / 100, min_bond_weight=bonds / 100,
                           max_stress_loss=stress_limit / 100, trading_cost_rate=fee / 10_000)
    try:
        packet = historical_packet(reserve)
        result = evaluate_overlay(packet, policy)
    except (ValueError, ArithmeticError) as error:
        st.error(f"Evaluation blocked. {error}")
        return

    st.header("Netflix valuation")
    st.write(f"Post-filing boundary {packet.analysis_at.isoformat()}. "
             f"Earlier regular close ${packet.price:.2f} at {packet.price_at.isoformat()}.")
    st.write("USD per post-split share. Standalone cash flows exclude the historical WBD transaction.")
    st.table([{"Case": case.name, "Operating cash excluded": f"${case.value_per_share:.2f}",
               "Original all-cash bridge": f"${case.all_cash_value_per_share:.2f}"} for case in packet.cases])
    st.write(f"Base headroom {result.headroom:.2%}. Valuation screen "
             f"{'passes' if result.valuation_passes else 'blocks'}.")

    st.header("Funded portfolio stress")
    _, net, vol = benchmark_annual_metrics()
    st.write("$5 million illustrative 60/40 reference, five-year mandate horizon. "
             f"Legacy classroom reference assumptions imply {net:.2%} annual net return and "
             f"{vol:.2%} annual volatility. Annual NFLX overlay estimates are unavailable.")
    st.table([{"Sleeve": sleeve, "Reference": f"{old:.2%}", "Proposed after costs": f"{new:.2%}"}
              for sleeve, old, new in zip(("Global equity", "IG bonds", "Direct NFLX"),
                                          result.reference_weights, result.proposed_weights, strict=True)])
    st.write(f"Global equity sale ${result.funding_sale_dollars:,.2f}. "
             f"NFLX buy ${result.buy_dollars:,.2f}. One-time cost ${result.trading_cost:,.2f}.")
    st.caption("Instantaneous repricing. Global equities −10%, IG bonds flat in every scenario. "
               "P&L includes displaced equity exposure and one-time trading costs.")
    st.table([{"Scenario": case.scenario, "NFLX repricing": f"{case.nflx_repricing:.2%}",
               "Reference P&L": f"${case.reference_pnl:,.2f}", "Proposed P&L": f"${case.proposed_pnl:,.2f}",
               "Incremental P&L": f"${case.incremental_pnl:,.2f}"} for case in result.stress])
    st.header("Eligibility and evidence")
    st.write(f"Model-screen eligible direct weight {result.modeled_eligible_weight:.2%}. "
             f"Cleared weight {result.cleared_weight:.2%}.")
    for reason in (*result.portfolio_failures, *result.evidence_gaps):
        st.markdown(f"- {reason}")
    with st.expander("Case assumptions and versions"):
        st.write(packet.source_version, packet.model_version, packet.validation_status)
        st.write(f"Diluted proxy: {SHARES:,.6f} million post-split shares.")
        st.json({name: asdict(assumptions) for name, assumptions in CASES.items()})


if __name__ == "__main__":
    main()
