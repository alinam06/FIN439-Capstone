"""Consistent visual encodings for financial metrics."""

import altair as alt
import pandas as pd

CARD = "#172436"
BORDER = "#263449"
TEXT = "#F8FAFC"
SLATE = "#94A3B8"
TEAL = "#2DB6AD"
BLUE = "#83ACEA"
PALETTE = [TEAL, BLUE, SLATE, "#B3B1E7", "#71C2DA"]


def finish(chart, height=245):
    return (chart.properties(height=height).configure(background=CARD)
            .configure_view(stroke=None)
            .configure_axis(labelColor=SLATE, titleColor=TEXT, gridColor=BORDER,
                            domainColor=SLATE, tickColor=SLATE, labelFontSize=11)
            .configure_legend(labelColor=TEXT, titleColor=TEXT, labelFontSize=11))


def valuation_chart(packet):
    values = pd.DataFrame({"Case": [row.name.replace("_", " ").title() for row in packet.cases],
                           "USD/share": [row.value_per_share for row in packet.cases]})
    order = ["Structural Impairment", "Low", "Base", "High"]
    bars = alt.Chart(values).mark_bar(cornerRadiusEnd=4, size=25).encode(
        y=alt.Y("Case:N", title=None, sort=order),
        x=alt.X("USD/share:Q", axis=alt.Axis(format="$,.0f")),
        color=alt.condition("datum.Case === 'Base'", alt.value(TEAL), alt.value(SLATE)),
        tooltip=["Case:N", alt.Tooltip("USD/share:Q", format="$,.2f")],
    )
    quote = alt.Chart(pd.DataFrame({"Quote": [packet.price]})).mark_rule(
        color=TEXT, strokeDash=[5, 4], size=2
    ).encode(x="Quote:Q", tooltip=[alt.Tooltip("Quote:Q", title="Historical close", format="$,.2f")])
    return finish(bars + quote, 180)


def allocation_chart(result):
    names = ["Global equity", "IG bonds", "Direct NFLX"]
    data = pd.DataFrame([
        {"Portfolio": label, "Sleeve": name, "Weight": value, "Order": index}
        for label, weights in (("Reference", result.reference_weights), ("Proposed", result.proposed_weights))
        for index, (name, value) in enumerate(zip(names, weights, strict=True))
    ])
    chart = alt.Chart(data).mark_bar(size=28, cornerRadiusEnd=3).encode(
        y=alt.Y("Portfolio:N", title=None, sort=["Reference", "Proposed"]),
        x=alt.X("Weight:Q", axis=alt.Axis(format=".0%"), scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("Sleeve:N", scale=alt.Scale(domain=names, range=[BLUE, SLATE, TEAL]),
                        legend=alt.Legend(orient="bottom", title=None)),
        order=alt.Order("Order:Q"),
        tooltip=["Portfolio:N", "Sleeve:N", alt.Tooltip("Weight:Q", format=".2%")],
    )
    return finish(chart, 115)


def timeseries(dates, paths, *, title, number_format, height=275):
    frame = pd.DataFrame(paths, index=pd.DatetimeIndex(dates, name="Month")).reset_index()
    frame = frame.melt("Month", var_name="Series", value_name="Value")
    chart = alt.Chart(frame).mark_line(strokeWidth=2.35).encode(
        x=alt.X("Month:T", title=None, axis=alt.Axis(format="%b %Y", tickCount=7)),
        y=alt.Y("Value:Q", axis=alt.Axis(format=number_format), title=title, scale=alt.Scale(zero=False)),
        color=alt.Color("Series:N", scale=alt.Scale(domain=list(paths), range=PALETTE[:len(paths)]),
                        legend=alt.Legend(orient="bottom", title=None)),
        tooltip=[alt.Tooltip("Month:T", format="%b %d, %Y"), "Series:N", alt.Tooltip("Value:Q", format=number_format)],
    ).interactive(bind_y=False)
    return finish(chart, height)


def heatmap(labels, matrix):
    data = pd.DataFrame([
        {"Row": row, "Column": col, "Correlation": matrix[i, j]}
        for i, row in enumerate(labels) for j, col in enumerate(labels)
    ])
    base = alt.Chart(data).encode(
        x=alt.X("Column:N", title=None, sort=list(labels), axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Row:N", title=None, sort=list(labels)),
    )
    cells = base.mark_rect(cornerRadius=4, stroke=BORDER, strokeWidth=2).encode(
        color=alt.Color("Correlation:Q", scale=alt.Scale(domain=[-1, 0, 1], range=["#4F467B", CARD, "#276C68"]),
                        legend=None),
        tooltip=["Row:N", "Column:N", alt.Tooltip("Correlation:Q", format=".3f")],
    )
    text = base.mark_text(color=TEXT, fontSize=15).encode(text=alt.Text("Correlation:Q", format=".2f"))
    return finish(cells + text, 245)


def stress_chart(held, active):
    values = pd.DataFrame(
        [{"Scenario": row.scenario.replace("_", " ").title(), "Case": label, "Incremental P&L": row.incremental_pnl}
         for label, result in (("Held", held), ("Active", active)) for row in result.stress]
    )
    chart = alt.Chart(values).mark_bar(cornerRadiusEnd=3).encode(
        y=alt.Y("Scenario:N", title=None, sort=["Structural Impairment", "Low", "Base", "High"]),
        yOffset="Case:N", x=alt.X("Incremental P&L:Q", axis=alt.Axis(format="$,.0f")),
        color=alt.Color("Case:N", scale=alt.Scale(domain=["Held", "Active"], range=[SLATE, TEAL]),
                        legend=alt.Legend(orient="bottom", title=None)),
        tooltip=["Scenario:N", "Case:N", alt.Tooltip("Incremental P&L:Q", format="$,.2f")],
    )
    return finish(chart, 220)
