"""Financial workspace views. All January results come from the active case."""

from dataclasses import replace

import numpy as np
import pandas as pd
import streamlit as st

from src import charts, research_data, valuation
from src.ai_review import system_review_ready
from src.formatting import short_usd
from src.historical_analytics import align_returns, annual_risk, drawdown, performance, portfolio_path
from src.integration import case_assumptions, evaluate_overlay
from src.presentation import chart, figures, insight, metrics, panel
from src.provider_state import load_provider_snapshots, monthly_coverage_status, status_rows
from src.reported_facts import FILING, reported_facts, reported_trend, statement_history
from src.workspace import calculate_case


def usd(value, decimals=0):
    return f"${value:,.{decimals}f}"


def table(rows, **formats):
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", column_config=formats)


LIMIT_LABELS = {
    "Incremental structural stress loss budget": "Additional loss under stress exceeds the limit",
    "Direct issuer concentration cap": "Netflix position exceeds the size limit",
    "Investment-grade bond floor": "Bond allocation is below the minimum",
    "Structural stress loss budget": "Portfolio loss under stress exceeds the limit",
}


def binding(case):
    result = case.result
    valuation = () if result.valuation_passes else ("Potential valuation upside is below the minimum.",)
    return valuation + tuple(LIMIT_LABELS.get(reason, reason) for reason in result.portfolio_failures)


def action(case):
    return "Do not initiate a position" if case.result.cleared_weight == 0 else "Review eligible allocation"


def signed_usd(value):
    return f"{'−' if value < 0 else '+'}{usd(abs(value), 2)}"


def cash_metric(label, amount):
    return label, short_usd(amount), f"Exact amount: {signed_usd(amount) if amount < 0 else usd(amount, 2)}"


def decision_conditions(case, *, include_valuation=True):
    packet, policy, result = case.packet, case.inputs.policy, case.result
    base = packet.cases[1].value_per_share
    if include_valuation:
        st.write(f"**Valuation.** At this base value and hurdle, a comparable price of "
                 f"{usd(base / (1 + policy.minimum_headroom), 2)} or lower would meet the screen. Verify the quote and disclosures before a new decision.")
    limit = policy.max_incremental_stress_loss * policy.portfolio_value
    st.write(f"**Downside.** Additional loss under stress of {usd(-result.stress[-1].incremental_pnl)} versus a "
             f"{usd(limit)} budget. Review position size and the funding sleeve under the approved stress assumptions.")
    st.write("**Implementation.** Verify liquidity reserve eligibility, indirect issuer exposure, execution capacity and costs. "
             "Resolve the standalone transaction scope and approve the mandate.")


def requirement_details(case):
    result, policy = case.result, case.inputs.policy
    loss = -result.stress[-1].incremental_pnl
    budget = policy.max_incremental_stress_loss * policy.portfolio_value
    messages = []
    if not result.valuation_passes:
        messages.append(f"Valuation implies {result.headroom:+.2%} versus {policy.minimum_headroom:+.2%} required.")
    for failure in result.portfolio_failures:
        if failure == "Incremental structural stress loss budget":
            detail = f"{usd(loss, 2)} versus a {usd(budget)} budget"
        elif failure == "Direct issuer concentration cap":
            detail = f"{result.proposed_weights[2]:.2%} versus a {policy.max_direct_weight:.2%} maximum"
        elif failure == "Investment-grade bond floor":
            detail = f"{result.proposed_weights[1]:.2%} versus a {policy.min_bond_weight:.2%} minimum"
        else:
            detail = f"{-result.stress[-1].proposed_pnl / policy.portfolio_value:.2%} versus a {policy.max_stress_loss:.2%} maximum"
        messages.append(f"{LIMIT_LABELS.get(failure, failure)}. {detail}.")
    return messages


def overview(case, baseline, adjustment):
    packet, policy, result = case.packet, case.inputs.policy, case.result
    base = packet.cases[1].value_per_share
    budget = policy.max_incremental_stress_loss * policy.portfolio_value
    loss = max(0., -result.stress[-1].incremental_pnl)
    ready = system_review_ready(st.session_state.get("research_records", []), case.version,
                                baseline.version if adjustment else None)
    wide, narrow = st.columns([1.7, 1], gap="medium")
    with wide:
        with panel("investment", action(case), "INVESTMENT RECOMMENDATION"):
            failures = requirement_details(case)
            if failures:
                insight(" ".join(failures), warning=True)
            else:
                insight("The modeled screens pass. Verify the mandate and execution evidence before any trade.")
            st.caption(f"Eligible weight {result.modeled_eligible_weight:.2%} · Approved weight {result.cleared_weight:.2%}")
    with narrow:
        with panel("readiness", "Pending committee judgment" if ready else "Defer pending verification",
                   "SYSTEM READINESS"):
            st.caption("The current AI findings have been reviewed. The committee has yet to decide on system use." if ready else
                       "Independent review of a current AI challenge is required before committee approval.")

    metrics([("Reference close", usd(packet.price, 2)),
             ("Base intrinsic value", usd(base, 2)),
             ("Implied upside / downside", f"{result.headroom:+.2%}", "Base intrinsic value divided by the historical closing price, minus one."),
             cash_metric("Approved investment", result.cleared_weight * policy.portfolio_value),
             cash_metric("Proposed buy", result.buy_dollars)])
    left, right = st.columns([1.15, 1], gap="medium")
    with left:
        with panel("valuation-comparison", "What is Netflix worth?", "USD per share · dashed line marks the historical close"):
            chart(charts.valuation_chart(packet))
            trigger = base / (1 + policy.minimum_headroom)
            st.write(f"**Reconsider at {usd(trigger, 2)} or lower** at this valuation and hurdle. Portfolio and execution checks still apply.")
    with right:
        with panel("stress-budget", "Portfolio downside", "Additional modeled loss versus the mandate’s risk budget"):
            chart(charts.loss_budget_chart(loss, budget))
            figures([("Additional loss", usd(loss, 2)), ("Budget", usd(budget)),
                     ("Over budget", usd(max(loss - budget, 0), 2))])
            st.caption("Instantaneous structural stress on the starting portfolio. This is not an expected annual loss.")

    actions = st.columns([1, 1, 1, 1])
    for column, label, page in zip(actions[:2], ("Inspect valuation", "Investigate portfolio risk"),
                                   ("Company Analysis", "Risk & Scenarios"), strict=True):
        column.button(label, on_click=st.session_state.__setitem__, args=("workspace_page", page))

    def open_decision_research():
        st.session_state.pop("market_research_selection", None)
        st.session_state.research_topic = "Which investment requirements are not met, and what price would meet the valuation hurdle?"
        st.session_state.workspace_page = "AI Research Copilot"

    actions[2].button("Research this decision", on_click=open_decision_research)
    with st.expander("Portfolio allocation and conditions for reconsideration"):
        st.html(charts.allocation_chart(result))
        st.caption("Proposed weights include trade costs.")
        decision_conditions(case, include_valuation=False)
    with st.expander("Filing facts and data sources"):
        snapshots, _ = load_provider_snapshots()
        facts, reconciled = reported_facts(snapshots["sec-nflx"])
        providers = status_rows(st.session_state.get("research_records", ()), st.session_state.get("purdue_model_list_at"),
                                snapshots=snapshots)
        table([{"Reported FY2025 SEC measure": label, "USD millions": amount} for label, amount in facts.items()],
              **{"USD millions": st.column_config.NumberColumn(format="localized")})
        st.caption("Reconciled to the local SEC download." if reconciled else "Frozen filing figures.")
        st.link_button("Open FY2025 filing", FILING)
        table(providers, Source=st.column_config.LinkColumn(display_text="Open source"))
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
    try:
        snapshot = research_data.read_snapshot("sec-nflx")
    except research_data.DataUnavailable:
        snapshot = None
        st.warning("Private SEC snapshot is unavailable. The frozen filing figures remain in use.")
    facts, reconciled = reported_facts(snapshot)
    if snapshot and not reconciled:
        st.warning("Cached SEC figures disagree with the frozen filing inputs. Review the discrepancy before using them.")
    timeline = statement_history(facts)
    latest, prior = timeline[-1], timeline[-2]
    reconciliation = valuation.base_reconciliation()
    metrics([("FY2025 revenue", f"${latest['Revenue']/1000:,.2f}B", f"USD millions: {latest['Revenue']:,.3f}"),
             ("Operating income", f"${latest['Operating income']/1000:,.2f}B", f"USD millions: {latest['Operating income']:,.3f}"),
             ("Operating margin", f"{latest['Operating margin']:.2%}", "Reported operating income divided by revenue."),
             ("Operating cash flow", f"${latest['Operating cash flow']/1000:,.2f}B", f"USD millions: {latest['Operating cash flow']:,.3f}")])
    reported, tab1, tab2, tab3 = st.tabs(["Reported performance", "Valuation & bridge", "Forecast statements", "Sensitivity"])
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
    with reported:
        margin_change = (latest["Operating margin"] - prior["Operating margin"]) * 100
        cash_change = latest["Operating cash flow"] / prior["Operating cash flow"] - 1
        insight(f"FY2025 revenue changed {latest['Revenue growth']:+.1%} year over year, reported operating margin moved "
                f"{margin_change:+.1f} percentage points, and operating cash flow changed {cash_change:+.1%}.",
                label="Year over year.")
        trends = st.columns(3, gap="small")
        trend_specs = (
            ("Revenue and operating income", charts.reported_columns(timeline)),
            ("Operating margin", charts.reported_line(reported_trend(facts), "Operating margin", ".1%", charts.BLUE)),
            ("Cash generation and capex", charts.reported_columns(timeline, fields=("Operating cash flow", "PP&E capex"))),
        )
        for column, (label, spec) in zip(trends, trend_specs, strict=True):
            with column:
                with panel(label, label):
                    chart(spec)
        with panel("capital-position", "Year-end capital position", "FY2025 consolidated balance sheet · USD"):
            figures([("Cash and equivalents", f"${latest['Cash and cash equivalents']/1000:,.2f}B"),
                     ("Debt carrying value", f"${latest['Debt carrying value']/1000:,.2f}B"),
                     ("Cash flow / revenue", f"{latest['Operating cash flow margin']:.2%}"),
                     ("Normalized operating margin", f"{reconciliation['normalized_ebit']/latest['Revenue']:.2%}")])
        with st.expander("Reported financial statements"):
            table(timeline, **{key: st.column_config.NumberColumn(format="percent") for key in
                              ("Revenue growth", "Operating margin", "Operating cash flow margin")})
            st.caption("USD millions unless marked as a ratio. PP&E capex is shown as a positive outflow. "
                       "Netflix reports content payments within operating cash flow. Operating cash flow less "
                       "PP&E capex is a historical cash measure, separate from projected free cash flow to the firm. "
                       "Cash and debt are year-end balances. Debt sums the short- and long-term carrying values. "
                       "The filing presents comparative balance sheets for FY2024 and FY2025.")
        st.link_button("Open Netflix FY2025 filing", FILING)
        if reconciled:
            st.caption(f"Core FY2025 facts reconciled to the SEC download retrieved {snapshot['retrieved_at']}.")
    valuation_controls(case, apply)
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
            budget = cols[2].number_input("Additional loss limit (%)", 0., 100., policy.max_incremental_stress_loss * 100)
            hurdle = cols[3].number_input("Minimum potential upside (%)", 0., 100., policy.minimum_headroom * 100)
            if st.form_submit_button("Evaluate hypothetical position"):
                apply(replace(inputs, policy=replace(policy, portfolio_value=nav, horizon_years=years,
                      annual_net_objective=objective / 100, reference_equity_weight=reference / 100,
                      proposed_weight=position / 100, funding_sleeve=funding, trading_cost_rate=fee / 10_000,
                      max_direct_weight=cap / 100, min_bond_weight=bonds / 100, liquidity_reserve=liquidity / 100,
                      max_incremental_stress_loss=budget / 100, minimum_headroom=hurdle / 100)))


def portfolio(case, apply):
    result, policy = case.result, case.inputs.policy
    stress = result.stress[-1]
    budget = policy.max_incremental_stress_loss * policy.portfolio_value
    loss = max(0., -stress.incremental_pnl)
    metrics([cash_metric("Portfolio size", policy.portfolio_value), cash_metric("Proposed Netflix buy", result.buy_dollars),
             ("Proposed Netflix weight", f"{result.proposed_weights[2]:.2%}"), cash_metric("Trading cost", result.trading_cost)])
    left, right = st.columns([1, 1], gap="medium")
    with left:
        with panel("allocation", "Where the money goes", "Weights after trading costs"):
            st.html(charts.allocation_chart(result))
            insight(f"{policy.funding_sleeve} funds the proposed purchase and trading fees.", label="Funding.")
            figures([("Funding sale", usd(result.funding_sale_dollars, 2)),
                     ("Post-trade portfolio", usd(policy.portfolio_value - result.trading_cost, 2))])
    with right:
        with panel("portfolio-stress", "What the trade adds to downside", "Structural stress · modeled change in portfolio value"):
            chart(charts.portfolio_pnl_chart(stress.reference_pnl, stress.proposed_pnl))
            use = f"{loss / budget:.0%} used" if budget else "Zero budget"
            figures([("Additional loss", usd(loss, 2)), ("Risk budget", usd(budget)), ("Budget use", use)])
    failures = requirement_details(case)
    if failures:
        insight(" ".join(failures), label="Investment requirements not met.", warning=True)
    with st.expander("Mandate and implementation assumptions"):
        st.write(f"{policy.horizon_years}-year horizon · {policy.annual_net_objective:.2%} annual net objective · "
                 f"{policy.min_bond_weight:.0%} bond floor · {policy.max_direct_weight:.0%} issuer cap · "
                 f"{policy.liquidity_reserve:.0%} target reserve. Rebalance annually or on material policy breach.")
        if policy.funding_sleeve == "Global equity":
            st.write(f"Displaced equity exposure: {usd(result.funding_sale_dollars, 2)}.")
    portfolio_controls(case, apply)
    with st.expander("Evidence needed before a trade"):
        for gap in result.evidence_gaps:
            st.write(gap)
    benchmark = case.evidence["evidence"]["PORTFOLIO"]
    st.caption(f"Forward classroom 60/40 reference: {benchmark['benchmark_annual_net']:.2%} net return assumption and "
               f"{benchmark['benchmark_annual_volatility']:.2%} volatility assumption. A forward NFLX overlay estimate is unavailable.")
    with st.expander("Historical risk context"):
        try:
            window = research_window(60)
            volatility, _, _ = annual_risk(window.monthly_returns)
            st.write(f"Updated 60-month realized asset volatility: "
                     f"NFLX {volatility[0]:.1%} · VT {volatility[1]:.1%} · LQD {volatility[2]:.1%}.")
            st.caption("December 2026 retrieval vintage. Open Market Research for the aligned portfolio comparison.")
        except (ValueError, KeyError):
            st.info("Historical risk estimates are unavailable. See Data & Validation for snapshot requirements.")


def research_window(months):
    snapshots = {symbol: research_data.read_snapshot(symbol) for symbol in research_data.SYMBOLS}
    if not all(snapshots.values()):
        raise ValueError("All three private snapshots are needed for aligned analytics.")
    return align_returns(snapshots, months)


def historical_comparison(overlay, reference):
    results = []
    for key, higher, lower, same in (
        ("annualized", "earned a higher annualized return", "earned a lower annualized return", "had similar annualized return"),
        ("volatility", "was more volatile", "was less volatile", "had similar volatility"),
        ("max_drawdown", "had a shallower worst drawdown", "had a deeper worst drawdown", "had a similar worst drawdown"),
    ):
        difference = (overlay[key] - reference[key]) * 100
        rounded = round(difference, 2)
        label = higher if rounded > 0 else lower if rounded < 0 else same
        results.append(f"{label} ({difference:+.2f} pp)" if rounded else label)
    return f"Relative to the VT/LQD proxy in this window, the proposed Netflix investment {results[0]}, {results[1]}, and {results[2]}."


def market_paths(case, window, annual_fee):
    base = np.array([0., .6, .4])
    policy = replace(case.inputs.policy, reference_equity_weight=.6)
    rate = policy.trading_cost_rate
    reference = portfolio_path(window, base, initial_weights=base, trade_rate=rate, annual_fee=annual_fee)
    paths = {"60/40 VT/LQD proxy": reference.nav}
    try:
        result = evaluate_overlay(case.packet, policy)
    except ValueError as error:
        return paths, str(error)
    equity, bonds, issuer = result.proposed_weights
    paths["Proposed Netflix investment"] = portfolio_path(
        window, (issuer, equity, bonds), initial_weights=base, trade_rate=rate, annual_fee=annual_fee).nav
    return paths, None


def market_research_context(case, months, annual_fee):
    window = research_window(months)
    paths, error = market_paths(case, window, annual_fee)
    labels = {"cumulative": "cumulative return", "annualized": "annualized return",
              "volatility": "annualized volatility", "max_drawdown": "maximum drawdown"}
    values = {f"{series} · {labels[key]} (%)": float(value * 100) for series, path in paths.items()
              for key, value in performance(path).items()}
    if error:
        values["Netflix comparison"] = "Unavailable under the selected funding policy."
    return values, {"ALPHA": {
        "source": "https://www.alphavantage.co/documentation/#monthlyadj",
        "period": f"{window.dates[0]} to {window.dates[-1]}",
        "retrieved_utc": window.vintages,
        "convention": "Realized returns from monthly adjusted closes. Annual rebalancing. VT/LQD proxy uses "
                      "global equities and investment-grade corporate bonds. No forecasts or January decision inputs.",
        "recurring_fee_bp": annual_fee * 10000, "trade_fee_one_way_bp": case.inputs.policy.trading_cost_rate * 10000,
    }}


def market(case):
    st.caption("Updated market research · Separate from the January decision and its AI evidence.")
    period, series = st.columns([1, 1])
    months = period.segmented_control("History window", [36, 60], default=36, format_func=lambda n: f"{n} months")
    instrument_mode = series.segmented_control("Compare", ["Portfolio paths", "Individual assets"], default="Portfolio paths")
    if months is None:
        return
    try:
        window = research_window(months)
    except (ValueError, KeyError) as error:
        st.warning(f"Historical analytics unavailable. {error}")
        st.write("From the project Terminal, run `python -m src.research_data NFLX` once, then repeat for VT and LQD if entitled. "
                 "Return to this page after the local snapshots are present. The January decision remains available offline.")
        return
    coverage = monthly_coverage_status(window.dates[-1].isoformat())
    if coverage.startswith("Stale"):
        st.caption(f"{coverage}. The historical window remains available from cache.")
    # The settings widget is rendered below the analysis. Its current value
    # is available before rendering on each Streamlit interaction.
    annual_fee = st.session_state.get("market_fee_bp", 15.) / 10000
    rate = case.inputs.policy.trading_cost_rate
    paths, error = market_paths(case, window, annual_fee)
    if error:
        st.warning(f"The proposed Netflix investment could not be compared for this allocation. {error}")
    st.caption(f"{window.dates[0]:%b %d, %Y} – {window.dates[-1]:%b %d, %Y} · "
               f"{months} monthly returns · Retrieved {max(window.vintages.values())[:10]} UTC")
    asset_paths = np.vstack((np.ones(3), np.cumprod(1 + window.monthly_returns, axis=0))) * 10_000
    vol, covariance, correlation = annual_risk(window.monthly_returns)
    individual = instrument_mode == "Individual assets"
    asset_series = dict(zip(research_data.SYMBOLS, asset_paths.T, strict=True))
    display = asset_series if individual else paths
    focus = st.selectbox("Summarize", tuple(display), width=300)
    selected_stats = performance(display[focus])
    metrics([(label, f"{selected_stats[key]:.2%}") for key, label in (
        ("cumulative", "Cumulative return"), ("annualized", "Annualized return"),
        ("volatility", "Annualized volatility"), ("max_drawdown", "Maximum drawdown"))])
    if not individual and "Proposed Netflix investment" in paths:
        comparison = performance(paths["Proposed Netflix investment"])
        reference = performance(paths["60/40 VT/LQD proxy"])
        insight(historical_comparison(comparison, reference), label="Historical comparison.")
    st.caption("Realized differences for the selected window. Portfolio values include the stated fees; individual asset paths are gross.")
    growth, losses, matrices = st.tabs(["Growth & performance", "Drawdowns", "Risk matrices"])
    with growth:
        with panel("historical-growth", "Growth of $10,000", "Adjusted monthly history"):
            chart(charts.timeseries(window.dates, display, title="Portfolio value (USD)" if not individual else
                                    "Asset value (USD)", number_format="$,.0f"))
        stats = [{"Series": label, **{metric.replace("_", " ").title(): f"{value:.2%}"
                                     for metric, value in performance(values).items()}}
                 for label, values in display.items()]
        table(stats)
    with losses:
        st.altair_chart(charts.timeseries(window.dates, {name: drawdown(values) for name, values in display.items()},
                                          title="Drawdown from peak", number_format=".1%"), width="stretch", theme=None)
    with matrices:
        metrics([(f"{symbol} volatility", f"{value:.2%}") for symbol, value in zip(research_data.SYMBOLS, vol, strict=True)])
        left, right = st.columns([.9, 1])
        with left:
            st.altair_chart(charts.heatmap(research_data.SYMBOLS, correlation), width="stretch", theme=None)
        with right:
            st.caption("Annualized sample covariance · decimal returns squared")
            st.dataframe(pd.DataFrame(covariance, index=research_data.SYMBOLS, columns=research_data.SYMBOLS).round(6), width="stretch")
            st.caption("Monthly sample correlation · unitless")
            st.dataframe(pd.DataFrame(correlation, index=research_data.SYMBOLS, columns=research_data.SYMBOLS).round(3), width="stretch")
    def open_market_research():
        st.session_state.market_research_selection = (months, annual_fee)
        st.session_state.workspace_page = "AI Research Copilot"

    st.button("Ask about these historical results", on_click=open_market_research)
    with st.expander("Comparison settings"):
        st.number_input("Historical comparison recurring fee (bp/year)", 0., 300., 15., step=5., key="market_fee_bp")
    with st.expander("Methodology and provider vintages"):
        st.write("VT represents global equity. LQD represents U.S. investment-grade corporate credit. The 60/40 is a proxy for this pair.")
        st.write(f"Asset series use consecutive adjusted closes, with no separate dividend additions. Portfolio paths use annual January "
                 f"rebalancing after entry, drift between rebalances, {rate * 10000:.1f} bp per dollar traded and "
                 f"{annual_fee * 10000:.1f} bp annual recurring fee applied monthly. The reference starts invested. The comparison includes trading costs for the initial Netflix purchase.")
        st.write("Annualized returns are geometric. Sample volatility scales by √12 and covariance by 12. The overlay is a retrospective "
                 "allocation comparison. Later corporate-action adjustments and the absence of out-of-sample validation limit its use.")
        table([{"Symbol": symbol, "Provider": "Alpha Vantage", "Retrieved UTC": timestamp}
               for symbol, timestamp in window.vintages.items()])


def risk(case, held, adjustment, apply):
    if st.button("Set current case as comparison baseline"):
        st.session_state.held_case = case
        held = case
    metrics([("Held base value", usd(held.packet.cases[1].value_per_share, 2)),
             ("Active base value", usd(case.packet.cases[1].value_per_share, 2)),
             cash_metric("Baseline extra loss", max(0, -held.result.stress[-1].incremental_pnl)),
             cash_metric("Current extra loss", max(0, -case.result.stress[-1].incremental_pnl))])
    if adjustment:
        st.write(f"Approved structural sensitivity: {adjustment['driver']} · {adjustment['delta']:+.2f} percentage points.")
    with panel("scenario-comparison", "Downside across valuation cases",
               "Additional portfolio gain or loss from the proposed trade · USD"):
        chart(charts.stress_chart(held.result, case.result))
    with st.expander("Exact scenario results"):
        table([{"Scenario": a.scenario.replace("_", " ").title(), "Active reference P&L": a.reference_pnl,
                "With Netflix": a.proposed_pnl, "Previous added gain/loss": h.incremental_pnl,
                "Current added gain/loss": a.incremental_pnl} for h, a in zip(held.result.stress, case.result.stress, strict=True)],
              **{name: st.column_config.NumberColumn(format="dollar") for name in (
                  "Active reference P&L", "With Netflix", "Previous added gain/loss", "Current added gain/loss")})
    insight(f"Baseline: {action(held)}. Active case: {action(case)}.", label="Investment recommendation.")
    with st.expander("Compare investment requirements"):
        for label, item in (("Baseline", held), ("Active case", case)):
            st.write(f"**{label}** · {' '.join(requirement_details(item)) or 'Implementation review remains open.'}")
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
    with st.expander("Reconsideration conditions"):
        decision_conditions(case)
