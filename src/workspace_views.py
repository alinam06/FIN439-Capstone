"""Financial workspace views. All January results come from the active case."""

from dataclasses import replace

import numpy as np
import pandas as pd
import streamlit as st

from src import charts, research_data, valuation
from src.ai_review import system_review_ready
from src.historical_analytics import align_returns, annual_risk, drawdown, performance, portfolio_path
from src.integration import case_assumptions, evaluate_overlay
from src.workspace import calculate_case


def usd(value, decimals=0):
    return f"${value:,.{decimals}f}"


def metrics(items):
    for column, (label, value) in zip(st.columns(len(items), gap="small"), items, strict=True):
        with column:
            with st.container(border=True, key=f"terminal-metrics-{label}"):
                st.metric(label, value)


def table(rows, **formats):
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", column_config=formats)


def binding(case):
    result = case.result
    return (("Base valuation headroom is below the hurdle.",) if not result.valuation_passes else ()) + result.portfolio_failures


def action(case):
    return "Hold at zero direct exposure" if case.result.cleared_weight == 0 else "Review cleared weight"


def signed_usd(value):
    return f"{'−' if value < 0 else '+'}{usd(abs(value), 2)}"


def decision_conditions(case):
    packet, policy, result = case.packet, case.inputs.policy, case.result
    base = packet.cases[1].value_per_share
    st.write(f"**Valuation.** At this base value and hurdle, a comparable price of "
             f"{usd(base / (1 + policy.minimum_headroom), 2)} or lower would meet the screen. Verify the quote and disclosures before a new decision.")
    limit = policy.max_incremental_stress_loss * policy.portfolio_value
    st.write(f"**Downside.** Incremental structural loss of {usd(-result.stress[-1].incremental_pnl)} versus a "
             f"{usd(limit)} budget. Review position size and the funding sleeve under the approved stress assumptions.")
    st.write("**Implementation.** Verify liquidity reserve eligibility, indirect issuer exposure, execution capacity and costs. "
             "Resolve the standalone transaction scope and approve the mandate.")


def overview(case, baseline, adjustment):
    packet, policy, result = case.packet, case.inputs.policy, case.result
    ready = system_review_ready(st.session_state.get("research_records", []), case.version,
                                baseline.version if adjustment else None)
    decision, review = st.columns([1.25, 1])
    with decision:
        with st.container(border=True, key="terminal-card-investment", gap="small"):
            st.caption("PROPOSED INVESTMENT ACTION")
            if binding(case):
                st.badge("Modeled gates blocked", color="red")
            st.subheader(action(case))
            st.write(f"Modeled eligible {result.modeled_eligible_weight:.2%} · Cleared weight {result.cleared_weight:.2%}")
    with review:
        with st.container(border=True, key="terminal-card-review", gap="small"):
            st.caption("PROPOSED SYSTEM-USE RECOMMENDATION")
            if not ready:
                st.badge("Human review pending", color="orange")
            st.subheader("Defer pending verification" if not ready else "Pending committee judgment")
            st.write("System approval is blocked pending current AI review." if not ready else
                     "Current AI dispositions are recorded. Committee validation remains open.")
    st.caption("Analyst approval pending · Live authorization $0")
    metrics([("Historical close", usd(packet.price, 2)), ("Base intrinsic value", usd(packet.cases[1].value_per_share, 2)),
             ("Valuation upside / downside", f"{result.headroom:+.2%}"), ("Portfolio value", usd(policy.portfolio_value))])
    metrics([("Proposed NFLX buy", usd(result.buy_dollars)),
             ("Cleared NFLX amount", usd(result.cleared_weight * policy.portfolio_value)),
             ("Incremental structural P&L", signed_usd(result.stress[-1].incremental_pnl)),
             ("Incremental loss budget", usd(policy.max_incremental_stress_loss * policy.portfolio_value))])
    if binding(case):
        st.warning(" · ".join(binding(case)))
    left, right = st.columns(2)
    with left:
        with st.container(border=True, key="terminal-card-valuation"):
            st.subheader("Valuation against historical close")
            st.altair_chart(charts.valuation_chart(packet), width="stretch", theme=None)
            st.caption("Dashed line indicates the January 23 regular-session close.")
    with right:
        with st.container(border=True, key="terminal-card-allocation"):
            st.subheader("Reference and proposed allocation")
            st.altair_chart(charts.allocation_chart(result), width="stretch", theme=None)
            st.caption("Proposed weights reflect the funding trade and its cost.")
    with st.expander("What would reopen the decision?", expanded=True):
        decision_conditions(case)
    with st.expander("System-use decision criteria"):
        st.markdown("**Approve** after reproduction, review, and intended-use checks. **Revise** for a repairable material weakness. "
                    "**Defer** for incomplete evidence or review. **Reject** if contradictory evidence or failed controls make the intended use unreliable.")


def valuation_controls(case, apply):
    inputs = case.inputs
    with st.expander("Edit valuation inputs"):
        with st.form("valuation-controls"):
            columns = st.columns(4)
            wacc = columns[0].number_input("Operating-case WACC (%)", 5., 20., inputs.valuation.wacc * 100, step=.25)
            terminal = columns[1].number_input("Terminal growth (%)", 0., 6., inputs.valuation.terminal_growth * 100, step=.25)
            growth = columns[2].number_input("Revenue growth shift (pp)", -5., 5., inputs.valuation.growth_shift * 100, step=.25)
            cash = columns[3].number_input("Operating cash exclusion ($m)", 0., valuation.OPENING["cash"], inputs.operating_cash)
            if st.form_submit_button("Apply valuation assumptions"):
                try:
                    settings = replace(inputs.valuation, wacc=wacc / 100, terminal_growth=terminal / 100, growth_shift=growth / 100)
                    apply(replace(inputs, valuation=settings, operating_cash=cash))
                except (ValueError, ArithmeticError) as error:
                    st.error(str(error))


def company(case, adjustment, apply):
    original = {
        "Revenue": valuation.FY25["revenue"], "Operating income": valuation.FY25["ebit"],
        "Cash and cash equivalents": valuation.OPENING["cash"], "Operating cash flow": valuation.FY25["cfo"],
    }
    try:
        snapshot = research_data.read_snapshot("sec-nflx")
    except research_data.DataUnavailable:
        snapshot = None
        st.warning("Private SEC snapshot is unavailable. The reconciled frozen filing figures remain in use.")
    if snapshot:
        reported = {label: fact["usd"] / 1_000_000 for label, fact in snapshot["facts"].items()}
        if reported != original:
            st.warning("Cached SEC figures disagree with the frozen filing inputs. Review the discrepancy before using them.")
            snapshot = None
    facts = reported if snapshot else original
    metrics([(label, f"${value / 1000:,.2f}bn") for label, value in facts.items()])
    st.caption(f"FY2025 Netflix 10-K · {research_data.ACCESSION} · Annual flows and Dec. 31 cash · USD")
    st.caption(f"SEC Company Facts · Retrieved {snapshot['retrieved_at']}" if snapshot else
               "Frozen SEC filing figures · Live credentials optional")
    st.link_button("Open SEC filing", "https://www.sec.gov/Archives/edgar/data/1065280/000106528026000034/0001065280-26-000034-index.htm")
    reconciliation = valuation.base_reconciliation()
    revenue = facts["Revenue"]
    metrics([("Reported EBIT margin", f"{facts['Operating income']/revenue:.2%}"),
             ("Normalized EBIT margin", f"{reconciliation['normalized_ebit']/revenue:.2%}"),
             ("Operating cash flow margin", f"{facts['Operating cash flow']/revenue:.2%}")])
    valuation_controls(case, apply)
    tab1, tab2, tab3 = st.tabs(["Valuation & bridge", "Forecast statements", "Sensitivity"])
    assumptions = case_assumptions(adjustment, case.inputs.valuation)
    with tab1:
        left, right = st.columns([1, 1])
        with left:
            st.altair_chart(charts.valuation_chart(case.packet), width="stretch", theme=None)
            table([{"Case": item.name.replace("_", " ").title(), "Excess-cash value/share": item.value_per_share,
                    "All-cash value/share": item.all_cash_value_per_share} for item in case.packet.cases],
                  **{column: st.column_config.NumberColumn(format="dollar") for column in
                     ("Excess-cash value/share", "All-cash value/share")})
        with right:
            base = assumptions["base"]
            bridge = valuation.value(valuation.forecast(base), base, operating_cash=case.inputs.operating_cash)
            table([{"Base enterprise-to-equity bridge": label, "USD millions": bridge[key]} for key, label in (
                ("pv_explicit", "PV of forecast FCFF"), ("pv_terminal", "PV of terminal value"), ("ev", "Enterprise value"),
                ("eligible_cash", "Cash and investments included"), ("debt", "Debt deduction"), ("equity", "Equity value"))],
                **{"USD millions": st.column_config.NumberColumn(format="localized")})
            st.caption(f"Terminal value is {bridge['terminal_share']:.1%} of enterprise value. Share denominator {valuation.SHARES:,.3f}m.")
    with tab2:
        selected = st.selectbox("Forecast case", tuple(assumptions), format_func=lambda s: s.replace("_", " ").title())
        forecast = valuation.forecast(assumptions[selected])
        lines = {"revenue": "Revenue", "gross_profit": "Gross profit", "ebit": "EBIT", "net_income": "Net income",
                 "cash": "Closing cash", "debt": "Closing debt", "content_assets": "Content assets",
                 "cfo": "Operating cash flow", "cfi": "Investing cash flow", "cff": "Financing cash flow",
                 "fcff": "FCFF", "fcfe": "FCFE"}
        st.caption("Forecast model estimates · USD millions")
        table([{"Line item": name, **{str(row["year"]): row[key] for row in forecast}} for key, name in lines.items()],
              **{str(row["year"]): st.column_config.NumberColumn(format="localized") for row in forecast})
        with st.expander("Forecast drivers"):
            from dataclasses import asdict
            st.json(asdict(assumptions[selected]))
    with tab3:
        base = assumptions["base"]
        forecast = valuation.forecast(base)
        cash = case.inputs.operating_cash
        columns = [base.terminal_g + delta for delta in (-.01, 0, .01)]
        output = []
        for wacc in (base.wacc - .01, base.wacc, base.wacc + .01):
            row = {"WACC": f"{wacc:.1%}"}
            for growth in columns:
                try:
                    row[f"Growth {growth:.1%}"] = usd(valuation.value(
                        forecast, replace(base, wacc=wacc, terminal_g=growth), operating_cash=cash)["price"], 2)
                except ValueError:
                    row[f"Growth {growth:.1%}"] = "Outside bounds"
            output.append(row)
        table(output)
        st.caption("USD per share. Base operating cash flows held fixed. WACC and terminal growth move by one percentage point.")
    with st.expander("Historical boundary, normalization and cash treatment"):
        st.write("The January 23 regular-session quote precedes the post-filing analysis boundary. Values are per post-split share, "
                 "using a diluted-share proxy. Standalone cash flows exclude the historical WBD transaction.")
        st.write("Normalized EBIT reverses the reported $619m cumulative Brazil operating charge. The $700m forecast deposit is "
                 "modeled once as a cash outflow. Opening cash excluded from the equity bridge and the forecast minimum cash constraint "
                 "are separately disclosed. The analyst must approve the reserve treatment.")


def portfolio_controls(case, apply):
    inputs, policy = case.inputs, case.inputs.policy
    with st.expander("Edit portfolio mandate"):
        with st.form("portfolio-controls"):
            cols = st.columns(4)
            nav = cols[0].number_input("Portfolio NAV ($)", min_value=1_000., max_value=1e10, value=float(policy.portfolio_value), step=100_000.)
            years = cols[1].number_input("Horizon (years)", 1, 30, policy.horizon_years)
            objective = cols[2].number_input("Annual net objective (%)", 0., 100., policy.annual_net_objective * 100)
            reference = cols[3].number_input("Reference equity weight (%)", 0., 100., policy.reference_equity_weight * 100)
            cols = st.columns(4)
            position = cols[0].number_input("NFLX purchase (% of starting portfolio)", 0., 100., policy.proposed_weight * 100)
            sleeves = ("Global equity", "IG bonds")
            funding = cols[1].selectbox("Funding sleeve", sleeves, index=sleeves.index(policy.funding_sleeve))
            fee = cols[2].number_input("Trading fee per side (bp)", 0., 1000., policy.trading_cost_rate * 10_000)
            cap = cols[3].number_input("Direct issuer cap (%)", 0., 100., policy.max_direct_weight * 100)
            cols = st.columns(4)
            bonds = cols[0].number_input("IG bond floor (%)", 0., 100., policy.min_bond_weight * 100)
            liquidity = cols[1].number_input("Proposed liquidity reserve (%)", 0., 100., policy.liquidity_reserve * 100)
            budget = cols[2].number_input("Incremental stress limit (%)", 0., 100., policy.max_incremental_stress_loss * 100)
            hurdle = cols[3].number_input("Minimum valuation upside (%)", 0., 100., policy.minimum_headroom * 100)
            if st.form_submit_button("Evaluate hypothetical position"):
                apply(replace(inputs, policy=replace(policy, portfolio_value=nav, horizon_years=years,
                      annual_net_objective=objective / 100, reference_equity_weight=reference / 100,
                      proposed_weight=position / 100, funding_sleeve=funding, trading_cost_rate=fee / 10_000,
                      max_direct_weight=cap / 100, min_bond_weight=bonds / 100, liquidity_reserve=liquidity / 100,
                      max_incremental_stress_loss=budget / 100, minimum_headroom=hurdle / 100)))


def portfolio(case, apply):
    result, policy = case.result, case.inputs.policy
    metrics([("Portfolio NAV", usd(policy.portfolio_value)), ("Investment horizon", f"{policy.horizon_years} years"),
             ("Annual net objective", f"{policy.annual_net_objective:.2%}"), ("Proposed direct NFLX", f"{result.proposed_weights[2]:.2%}")])
    portfolio_controls(case, apply)
    left, right = st.columns(2)
    with left:
        st.subheader("Post-cost allocation")
        st.altair_chart(charts.allocation_chart(result), width="stretch", theme=None)
        table([{"Sleeve": name, "Reference": f"{before:.2%}", "Proposed": f"{after:.2%}"}
               for name, before, after in zip(("Global equity", "IG bonds", "Direct NFLX"),
                                              result.reference_weights, result.proposed_weights, strict=True)])
    with right:
        st.subheader("Funding trade")
        table([{"Cash flow": label, "USD": value} for label, value in (
            (f"{policy.funding_sleeve} sale", result.funding_sale_dollars), ("NFLX purchase", result.buy_dollars),
            ("One-time trading costs", result.trading_cost), ("Total portfolio value after costs",
                                                               policy.portfolio_value - result.trading_cost),
            ("Displaced equity exposure", result.funding_sale_dollars if policy.funding_sleeve == "Global equity" else 0.))],
            USD=st.column_config.NumberColumn(format="dollar"))
        st.caption(f"IG floor {policy.min_bond_weight:.0%} · Issuer cap {policy.max_direct_weight:.0%} · "
                   f"Proposed reserve {policy.liquidity_reserve:.0%} · Rebalance annually or on material policy breach.")
    st.warning(" · ".join(result.evidence_gaps))
    benchmark = case.evidence["evidence"]["PORTFOLIO"]
    st.caption(f"Forward classroom 60/40 reference: {benchmark['benchmark_annual_net']:.2%} net return assumption and "
               f"{benchmark['benchmark_annual_volatility']:.2%} volatility assumption. A forward NFLX overlay estimate is unavailable.")
    with st.expander("Historical risk context"):
        try:
            window = research_window(60)
            volatility, _, _ = annual_risk(window.monthly_returns)
            st.write(f"Later-vintage 60-month realized asset volatility: "
                     f"NFLX {volatility[0]:.1%} · VT {volatility[1]:.1%} · LQD {volatility[2]:.1%}.")
            st.caption("December 2026 retrieval vintage. Open Market Research for the aligned portfolio comparison.")
        except (ValueError, KeyError):
            st.info("Historical risk estimates are unavailable. See Data & Validation for snapshot requirements.")


def research_window(months):
    snapshots = {symbol: research_data.read_snapshot(symbol) for symbol in research_data.SYMBOLS}
    if not all(snapshots.values()):
        raise ValueError("All three private snapshots are needed for aligned analytics.")
    return align_returns(snapshots, months)


def market(case):
    st.info("Later-vintage research workspace. Separate from the January decision and its AI evidence.")
    months = st.segmented_control("Monthly return observations", [36, 60], default=36, format_func=lambda n: f"{n} months")
    if months is None:
        return
    try:
        window = research_window(months)
    except (ValueError, KeyError) as error:
        st.warning(f"Historical analytics unavailable. {error}")
        st.write("From the project Terminal, run `python -m src.research_data NFLX` once, then repeat for VT and LQD if entitled. "
                 "Return to this page after the local snapshots are present. The January decision remains available offline.")
        return
    base = np.array([0., .6, .4])
    # Fixed 60/40 research base. The scenario's proposed position, funding and fee stay shared.
    policy = replace(case.inputs.policy, reference_equity_weight=.6)
    st.caption(f"{window.dates[0]:%b %d, %Y} – {window.dates[-1]:%b %d, %Y} · "
               f"{len(window.dates)} aligned prices · {months} monthly returns · "
               f"Latest retrieval {max(window.vintages.values())[:10]} UTC")
    annual_fee = st.number_input("Historical comparison recurring fee (bp/year)", 0., 300., 15., step=5.) / 10000
    rate = policy.trading_cost_rate
    ref = portfolio_path(window, base, initial_weights=base, trade_rate=rate, annual_fee=annual_fee)
    paths = {"60/40 VT/LQD proxy": ref.nav}
    try:
        hypothetical = evaluate_overlay(case.packet, policy)
    except ValueError as error:
        st.warning(f"Funded historical overlay unavailable for this research allocation. {error}")
    else:
        equity, bonds, issuer = hypothetical.proposed_weights
        overlay = portfolio_path(window, (issuer, equity, bonds), initial_weights=base, trade_rate=rate, annual_fee=annual_fee)
        paths["Funded NFLX overlay"] = overlay.nav
    asset_paths = np.vstack((np.ones(3), np.cumprod(1 + window.monthly_returns, axis=0))) * 10_000
    vol, covariance, correlation = annual_risk(window.monthly_returns)
    growth, losses, matrices = st.tabs(["Growth & performance", "Drawdowns", "Risk matrices"])
    with growth:
        st.subheader("Growth of $10,000")
        instrument_mode = st.segmented_control("Performance comparison", ["Portfolio paths", "Individual assets"], default="Portfolio paths")
        display = (dict(zip(research_data.SYMBOLS, asset_paths.T, strict=True)) if instrument_mode == "Individual assets" else paths)
        st.altair_chart(charts.timeseries(window.dates, display, title="Portfolio or asset value", number_format="$,.0f"), width="stretch", theme=None)
        stats = [{"Series": label, **{metric.replace("_", " ").title(): f"{value:.2%}"
                                     for metric, value in performance(values).items()}}
                 for label, values in (paths | dict(zip(research_data.SYMBOLS, asset_paths.T, strict=True))).items()]
        table(stats)
    with losses:
        st.altair_chart(charts.timeseries(window.dates, {name: drawdown(values) for name, values in paths.items()},
                                          title="Drawdown from peak", number_format=".1%"), width="stretch", theme=None)
    with matrices:
        metrics([(f"{symbol} realized volatility", f"{value:.2%}") for symbol, value in zip(research_data.SYMBOLS, vol, strict=True)])
        left, right = st.columns([.9, 1])
        with left:
            st.altair_chart(charts.heatmap(research_data.SYMBOLS, correlation), width="stretch", theme=None)
        with right:
            st.caption("Annualized sample covariance · decimal returns squared")
            st.dataframe(pd.DataFrame(covariance, index=research_data.SYMBOLS, columns=research_data.SYMBOLS).round(6), width="stretch")
            st.caption("Monthly sample correlation · unitless")
            st.dataframe(pd.DataFrame(correlation, index=research_data.SYMBOLS, columns=research_data.SYMBOLS).round(3), width="stretch")
    with st.expander("Methodology and provider vintages"):
        st.write("VT represents global equity. LQD represents U.S. investment-grade corporate credit. The 60/40 is a proxy for this pair.")
        st.write(f"Asset series use consecutive adjusted closes, with no separate dividend additions. Portfolio paths use annual January "
                 f"rebalancing after entry, drift between rebalances, {rate * 10000:.1f} bp per dollar traded and "
                 f"{annual_fee * 10000:.1f} bp annual recurring fee applied monthly. The reference starts invested. The overlay charges its entry trade.")
        st.write("Annualized returns are geometric. Sample volatility scales by √12 and covariance by 12. The overlay is a retrospective "
                 "allocation comparison. Later corporate-action adjustments and the absence of out-of-sample validation limit its use.")
        table([{"Symbol": symbol, "Provider": "Alpha Vantage", "Retrieved UTC": timestamp}
               for symbol, timestamp in window.vintages.items()])


def risk(case, held, adjustment, apply):
    if st.button("Hold active case for comparison"):
        st.session_state.held_case = case
        held = case
    metrics([("Held base value/share", usd(held.packet.cases[1].value_per_share, 2)),
             ("Active base value/share", usd(case.packet.cases[1].value_per_share, 2)),
             ("Held structural incremental P&L", signed_usd(held.result.stress[-1].incremental_pnl)),
             ("Active structural incremental P&L", signed_usd(case.result.stress[-1].incremental_pnl))])
    with st.expander("Edit scenario shocks"):
        with st.form("risk-controls"):
            policy = case.inputs.policy
            left, right = st.columns(2)
            equity = left.number_input("Global equity shock (%)", -100., 100., policy.equity_shock * 100)
            bond = right.number_input("IG bond shock (%)", -100., 100., policy.bond_shock * 100)
            if st.form_submit_button("Apply scenario shocks"):
                apply(replace(case.inputs, policy=replace(policy, equity_shock=equity / 100, bond_shock=bond / 100)))
    valuation_controls(case, apply)
    portfolio_controls(case, apply)
    if adjustment:
        st.write(f"Approved structural sensitivity: {adjustment['driver']} · {adjustment['delta']:+.2f} percentage points.")
    st.altair_chart(charts.stress_chart(held.result, case.result), width="stretch", theme=None)
    table([{"Scenario": a.scenario.replace("_", " ").title(), "Active reference P&L": a.reference_pnl,
            "Active funded P&L": a.proposed_pnl, "Held incremental P&L": h.incremental_pnl,
            "Active incremental P&L": a.incremental_pnl} for h, a in zip(held.result.stress, case.result.stress, strict=True)],
          **{name: st.column_config.NumberColumn(format="dollar") for name in (
              "Active reference P&L", "Active funded P&L", "Held incremental P&L", "Active incremental P&L")})
    st.write(f"**Held action:** {action(held)} · **Active action:** {action(case)}")
    for label, item in (("Held constraints", held), ("Active constraints", case)):
        st.write(f"**{label}** — {' · '.join(binding(item)) or 'No modeled limit breached. Implementation review remains open.'}")
    with st.expander("Reversal conditions"):
        decision_conditions(case)
