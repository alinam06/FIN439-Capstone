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


def allocation_segments(result):
    """Explicit horizontal bounds avoid stacked renderer ambiguity for zero weights."""
    names = ["Global equity", "IG bonds", "Direct NFLX"]
    rows = []
    for portfolio, weights in (("Reference", result.reference_weights), ("Proposed", result.proposed_weights)):
        start = 0.
        for name, weight in zip(names, weights, strict=True):
            end = start + weight
            if weight > 1e-12:
                rows.append({"Portfolio": portfolio, "Sleeve": name, "Weight": weight,
                             "Start": start, "End": end, "Middle": (start + end) / 2})
            start = end
    return rows


def allocation_chart(result):
    names = ["Global equity", "IG bonds", "Direct NFLX"]
    axis = alt.Axis(values=[0, .25, .5, .75, 1], format=".0%", tickSize=3, labelPadding=5)
    base = alt.Chart(pd.DataFrame(allocation_segments(result))).encode(
        y=alt.Y("Portfolio:N", title=None, sort=["Reference", "Proposed"],
                scale=alt.Scale(paddingInner=.43, paddingOuter=.25),
                axis=alt.Axis(labelLimit=110, labelPadding=9)),
    )
    bars = base.mark_bar(stroke=CARD, strokeWidth=1).encode(
        x=alt.X("Start:Q", title=None, axis=axis, scale=alt.Scale(domain=[0, 1], nice=False)),
        x2="End:Q",
        color=alt.Color("Sleeve:N", scale=alt.Scale(domain=names, range=[BLUE, SLATE, TEAL]),
                        legend=alt.Legend(orient="bottom", direction="horizontal", columns=2, title=None,
                                          labelLimit=130, offset=12, columnPadding=14)),
        tooltip=["Portfolio:N", "Sleeve:N", alt.Tooltip("Weight:Q", format=".2%")],
    )
    # Narrow bands are exact in hover and in the submitted allocation table.
    labels = base.transform_filter("datum.Weight >= 0.13").mark_text(color="#0C1421", fontSize=12,
                                                                       fontWeight=600).encode(
        x=alt.X("Middle:Q", title=None, scale=alt.Scale(domain=[0, 1], nice=False)),
        text=alt.Text("Weight:Q", format=".1%"))
    return finish(bars + labels, 94)


def loss_budget_chart(loss, budget):
    data = pd.DataFrame({"Measure": ["Structural loss", "Risk budget"], "USD": [loss, budget]})
    chart = alt.Chart(data).mark_bar(size=17, cornerRadiusEnd=3).encode(
        y=alt.Y("Measure:N", title=None, sort=["Structural loss", "Risk budget"]),
        x=alt.X("USD:Q", title=None, axis=alt.Axis(format="$~s", tickCount=4), scale=alt.Scale(zero=True)),
        color=alt.condition("datum.Measure === 'Structural loss'",
                            alt.value("#F09A9D" if loss > budget else TEAL), alt.value(SLATE)),
        tooltip=["Measure:N", alt.Tooltip("USD:Q", format="$,.2f")],
    )
    return finish(chart, 82)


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


def reported_line(rows, field, number_format, color):
    chart = alt.Chart(pd.DataFrame(rows)).mark_line(
        color=color, strokeWidth=2.5, point=alt.OverlayMarkDef(filled=True, size=65)
    ).encode(x=alt.X("Year:O", title=None),
             y=alt.Y(field=field, type="quantitative", title=field,
                     axis=alt.Axis(format=number_format), scale=alt.Scale(zero=False)),
             tooltip=[alt.Tooltip("Year:O"), alt.Tooltip(field=field, type="quantitative", format=number_format)])
    return finish(chart, 168)
