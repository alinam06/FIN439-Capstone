"""Shared Streamlit presentation. Financial values are supplied by the caller."""

from html import escape

import streamlit as st


def sidebar_navigation(pages):
    st.html('<div class="bp-brand"><span class="bp-monogram">BP</span>'
            '<div><strong>BoilerPortfolio</strong><small>INVESTMENT RESEARCH</small></div></div>')
    with st.container(key="bp-navigation", gap="small"):
        st.caption("WORKSPACE")
        return st.radio("Workspace navigation", pages, label_visibility="collapsed", key="workspace_page")


def company_header(page, case, *, market=False):
    packet, policy = case.packet, case.inputs.policy
    scope = "Updated market research" if market else f"{packet.analysis_at:%b %d, %Y} · Historical decision"
    st.html(f'<div class="bp-case-header"><div class="bp-company"><span class="bp-ticker">NFLX</span>'
            f'<strong>Netflix, Inc.</strong><span class="bp-boundary">{escape(scope)}</span></div>'
            f'<span class="bp-market">{escape(packet.currency)} · {policy.horizon_years}-year mandate</span></div>')
    with st.container(key="bp-page-title"):
        st.title(page)


def panel(key, title, note=None):
    box = st.container(key=f"bp-panel-{key}", border=True, gap="small")
    box.subheader(title)
    if note:
        box.caption(note)
    return box


def metrics(items):
    """Aligned financial KPIs with native help text and selectable values."""
    with st.container(key=f"bp-metrics-{items[0][0]}", border=True, gap="small"):
        for column, (label, value, *detail) in zip(st.columns(len(items), gap="small"), items, strict=True):
            column.metric(label, value, help=detail[0] if detail else None)


def figures(items):
    """Compact readout for secondary metrics and AI result cards."""
    cells = "".join(f'<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>' for label, value in items)
    st.html(f'<dl class="bp-figures" aria-label="Key financial figures">{cells}</dl>')


def insight(text, *, label=None, warning=False):
    heading = f"<strong>{escape(label)}</strong> " if label else ""
    st.html(f'<p class="bp-insight{" bp-insight-risk" if warning else ""}">{heading}{escape(text)}</p>')


def chart(spec):
    st.altair_chart(spec, width="stretch", theme=None)


def conversation_message(role):
    return st.chat_message(role, avatar=":material/person:" if role == "user" else ":material/insights:")
