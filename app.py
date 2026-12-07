"""BoilerPortfolio · one January decision and a separate later-vintage market workspace."""

from pathlib import Path

import streamlit as st

from src.data_view import data_validation
from src.review_view import research_copilot
from src.workspace import DEFAULT_INPUTS, calculate_case
from src.workspace_views import company, market, market_research_context, overview, portfolio, risk

PAGES = ("Executive Overview", "Company Analysis", "Portfolio Intelligence", "Market Research",
         "Risk & Scenarios", "AI Research Copilot", "Data & Validation")


def commit_inputs(inputs, *, restored=False):
    try:
        calculate_case(inputs)
    except (ValueError, ArithmeticError) as error:
        st.error(f"Inputs not applied. {error}")
        return
    previous = st.session_state.workspace_inputs
    if previous != inputs or restored:
        st.session_state.workspace_inputs = inputs
        st.session_state.pop("approved_scenario", None)
        st.rerun()
    st.caption("The active inputs are already up to date.")


def main():
    st.set_page_config(page_title="BoilerPortfolio", layout="wide", initial_sidebar_state="expanded")
    st.html(Path(__file__).resolve().parent / ".streamlit" / "terminal.css")
    state = st.session_state
    inputs = state.setdefault("workspace_inputs", DEFAULT_INPUTS)
    baseline = calculate_case(inputs)
    active = state.get("approved_scenario")
    if active and active["parent"] != baseline.version:
        del state["approved_scenario"]
        active = None
    adjustment = active["adjustment"] if active else None
    case = calculate_case(inputs, adjustment) if adjustment else baseline
    with st.sidebar:
        st.title("BoilerPortfolio")
        st.caption("AI Investment Intelligence")
        with st.container(key="terminal-nav", gap="small"):
            page = st.radio("Workspace navigation", PAGES, label_visibility="collapsed", key="workspace_page")
        st.caption(f"Netflix · {inputs.policy.horizon_years}-year mandate")
        with st.expander("Case details"):
            st.caption(f"January 23, 2026 · Case {case.version[:12]}")
        if active and st.button("Remove approved stress comparison"):
            del state["approved_scenario"]
            st.rerun()
        with st.expander("Reset decision inputs"):
            confirmed = st.checkbox("Confirm reset to January defaults")
            if st.button("Reset to default", disabled=not confirmed):
                state.pop("held_case", None)
                commit_inputs(DEFAULT_INPUTS, restored=True)

    market_selection = state.get("market_research_selection") if page == "AI Research Copilot" else None
    st.caption("NETFLIX · NFLX  /  " + (
        "UPDATED MARKET RESEARCH" if page == "Market Research" or market_selection else
        "JANUARY 23, 2026 · HISTORICAL DECISION"))
    st.title("Research Copilot" if page == "AI Research Copilot" else page)
    if page == "Executive Overview":
        overview(case, baseline, adjustment)
    elif page == "Company Analysis":
        company(case, adjustment, commit_inputs)
    elif page == "Portfolio Intelligence":
        portfolio(case, commit_inputs)
    elif page == "Market Research":
        market(case)
    elif page == "Risk & Scenarios":
        risk(case, state.get("held_case") or calculate_case(), adjustment, commit_inputs)
    elif page == "AI Research Copilot":
        context = None
        if market_selection:
            try:
                context = market_research_context(case, *market_selection)
            except (ValueError, KeyError):
                st.warning("The selected market comparison is unavailable. January research remains below.")
                state.pop("market_research_selection", None)
        research_copilot(case.evidence, baseline.version, inputs.policy, market_context=context)
    elif page == "Data & Validation":
        data_validation(case, commit_inputs)


if __name__ == "__main__":
    main()
