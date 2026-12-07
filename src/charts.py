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
    """Two native HTML rows, without coupled axes, legends, or overlay labels."""
    names = ("Global equity", "IG bonds", "Direct NFLX")
    colors = (BLUE, SLATE, TEAL)
    rows = []
    for label, weights in (("Reference", result.reference_weights), ("Proposed", result.proposed_weights)):
        segments, legend = [], []
        for name, color, weight in zip(names, colors, weights, strict=True):
            percent = f"{weight:.2%}"
            if weight > 0:
                segments.append(f'<span title="{name}: {percent}" '
                                f'style="width:{weight:.8%};background:{color}"></span>')
            legend.append(f'<span><i style="background:{color}"></i>{name} <strong>{percent}</strong></span>')
        rows.append(f'<div class="allocation-row"><h4>{label}</h4>'
                    f'<div class="allocation-bar" aria-hidden="true">{"".join(segments)}</div>'
                    f'<div class="allocation-legend">{"".join(legend)}</div></div>')
    return f'<div class="allocation-panel" aria-label="Reference and proposed portfolio weights">{"".join(rows)}</div>'


def loss_budget_chart(loss, budget):
    data = pd.DataFrame({"Measure": ["Added loss", "Loss budget", "Over budget"],
                         "USD": [loss, budget, max(loss - budget, 0)]})
    chart = alt.Chart(data).mark_bar(size=15, cornerRadiusEnd=3).encode(
        y=alt.Y("Measure:N", title=None, sort=["Added loss", "Loss budget", "Over budget"],
                axis=alt.Axis(labelLimit=130, labelPadding=8)),
        x=alt.X("USD:Q", title=None, axis=alt.Axis(format="$~s", tickCount=4), scale=alt.Scale(zero=True)),
        color=alt.condition(f"datum.Measure === 'Loss budget' || {str(loss <= budget).lower()}",
                            alt.value(SLATE), alt.value("#F09A9D")),
        tooltip=["Measure:N", alt.Tooltip("USD:Q", format="$,.2f")],
    )
    return finish(chart, 98)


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
        [{"Scenario": row.scenario.replace("_", " ").title(), "Case": label, "Added gain/loss": row.incremental_pnl}
         for label, result in (("Held", held), ("Active", active)) for row in result.stress]
    )
    chart = alt.Chart(values).mark_bar(cornerRadiusEnd=3).encode(
        y=alt.Y("Scenario:N", title=None, sort=["Structural Impairment", "Low", "Base", "High"]),
        yOffset="Case:N", x=alt.X("Added gain/loss:Q", axis=alt.Axis(format="$,.0f")),
        color=alt.Color("Case:N", scale=alt.Scale(domain=["Held", "Active"], range=[SLATE, TEAL]),
                        legend=alt.Legend(orient="bottom", title=None)),
        tooltip=["Scenario:N", "Case:N", alt.Tooltip("Added gain/loss:Q", format="$,.2f")],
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


def reported_columns(rows, fields=("Revenue", "Operating income")):
    points = [{"Year": row["Year"], "Measure": field, "USD billions": row[field] / 1000}
              for row in rows for field in fields]
    chart = alt.Chart(pd.DataFrame(points)).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("Year:O", title=None, axis=alt.Axis(labelAngle=0)),
        xOffset="Measure:N",
        y=alt.Y("USD billions:Q", title="USD billions", axis=alt.Axis(tickCount=4)),
        color=alt.Color("Measure:N", scale=alt.Scale(domain=list(fields), range=[TEAL, BLUE]),
                        legend=alt.Legend(orient="bottom", title=None, columns=1)),
        tooltip=["Year:O", "Measure:N", alt.Tooltip("USD billions:Q", format=",.3f")],
    )
    return finish(chart, 145)


def portfolio_pnl_chart(reference, proposed):
    data = pd.DataFrame({"Portfolio": ["Reference", "With Netflix"], "P&L": [reference, proposed]})
    chart = alt.Chart(data).mark_bar(size=17, cornerRadiusEnd=3).encode(
        y=alt.Y("Portfolio:N", title=None, sort=["Reference", "With Netflix"]),
        x=alt.X("P&L:Q", title="Change in portfolio value (USD)", axis=alt.Axis(format="$~s", tickCount=4)),
        color=alt.condition("datum.Portfolio === 'Reference'", alt.value(SLATE),
                            alt.value("#DA8990" if proposed < reference else TEAL)),
        tooltip=["Portfolio:N", alt.Tooltip("P&L:Q", format="$,.2f")],
    )
    return finish(chart, 86)
