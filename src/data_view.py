"""Explicit provider refresh, validation evidence, and case portability."""

import os

import streamlit as st

from src import research_data
from src.local_settings import local_settings
from src.workspace import export_case, restore_case
from src.workspace_views import table

DATASETS = ("NFLX", "VT", "LQD", "sec-nflx")
SOURCE_INFO = {
    "Purdue GenAI Studio": "https://docs.rcac.purdue.edu/services/genai/api/",
    "Alpha Vantage": "https://www.alphavantage.co/documentation/",
    "SEC EDGAR": "https://www.sec.gov/search-filings/edgar-application-programming-interfaces",
}


def provider_status():
    try:
        settings = local_settings(("ALPHAVANTAGE_API_KEY", "ALPHA_VANTAGE_API_KEY", "SEC_USER_AGENT"))
    except (OSError, ValueError):
        settings = {}
    configured = (
        bool(os.getenv("GENAI_API_KEY", "").strip() and os.getenv("GENAI_MODEL", "").strip()),
        bool(settings.get("ALPHAVANTAGE_API_KEY") or settings.get("ALPHA_VANTAGE_API_KEY")),
        bool(settings.get("SEC_USER_AGENT")),
    )
    table([{"Provider": name, "Local configuration": "Present" if status else "Missing or incomplete",
            "Source": link} for (name, link), status in zip(SOURCE_INFO.items(), configured, strict=True)],
          Source=st.column_config.LinkColumn("Source", display_text="Provider documentation"))
    state = st.session_state
    live_completions = [record.recorded_at_utc for record in state.get("research_records", ())
                        if record.route == "purdue_api"]
    status = (f"Last session completion received {max(live_completions)}." if live_completions else
              "Model-list request succeeded in this session." if state.get("purdue_models") else
              "No live Purdue call verified in this session.")
    st.caption(f"Purdue · {status} Student separately verified authenticated transport in Stage 3B.")


def cached_coverage():
    rows = []
    for dataset in DATASETS:
        try:
            snapshot = research_data.read_snapshot(dataset)
        except research_data.DataUnavailable:
            st.warning(f"{dataset}: private snapshot is incompatible.")
            continue
        if snapshot is None:
            continue
        if dataset == "sec-nflx":
            rows.append({"Dataset": "Netflix 10-K", "Classification": "Reported annual USD facts",
                         "Observations": f"{len(snapshot['facts'])} FY2025 facts · accession {snapshot['accession']}",
                         "Retrieved UTC": snapshot["retrieved_at"]})
        else:
            months = snapshot["months"]
            rows.append({"Dataset": dataset, "Classification": "Observed adjusted/raw USD monthly closes",
                         "Observations": f"{len(months)} · {months[0]['date']} – {months[-1]['date']}",
                         "Retrieved UTC": snapshot["retrieved_at"]})
    if rows:
        table(rows)
    else:
        st.info("No local provider snapshots available. The frozen January case runs offline.")


def data_validation(case, restore):
    providers, files, evidence = st.tabs(["Sources & refresh", "Case files", "Validation"])
    with providers:
        provider_status()
        cached_coverage()
        st.caption("Cached retrieval is independent of the January decision. App startup makes no provider requests.")
        with st.expander("Refresh a single private dataset"):
            with st.form("refresh-provider", clear_on_submit=True):
                dataset = st.selectbox("Dataset to refresh", DATASETS, format_func=lambda name:
                                       "SEC Netflix FY2025 10-K" if name == "sec-nflx" else f"Alpha Vantage · {name}")
                confirmed = st.checkbox("I confirm this provider request and local snapshot update.")
                if st.form_submit_button("Refresh selected dataset"):
                    if not confirmed:
                        st.warning("Confirm the provider request before refreshing.")
                    else:
                        try:
                            with st.spinner(f"Refreshing {dataset}"):
                                snapshot, _ = research_data.retrieve(dataset, refresh=True)
                        except research_data.DataUnavailable as error:
                            st.error(f"{error} Existing research and January decision remain available.")
                        except (OSError, ValueError):
                            st.error("Research refresh failed. Existing research and January decision remain available.")
                        else:
                            st.session_state.last_refresh = f"{dataset} retrieved at {snapshot['retrieved_at']}."
                            st.rerun()
        if message := st.session_state.get("last_refresh"):
            st.success(message)
    with files:
        st.download_button("Download financial case snapshot", export_case(case),
                           "boilerportfolio.financial-case.json", "application/json")
        st.caption("Restore recalculates from January case inputs. Uploaded outputs and AI approval are ignored. AI review logs remain separate.")
        uploaded = st.file_uploader("Upload a versioned January case", type=["json"])
        if st.button("Validate and restore case", disabled=uploaded is None):
            try:
                candidate = restore_case(uploaded.getvalue())
            except (ValueError, ArithmeticError) as error:
                st.error(f"Case not restored. {error}")
            else:
                restore(candidate.inputs, restored=True)
    with evidence:
        st.subheader("Model evidence")
        st.write("Frozen January 23, 2026 decision with offline source inputs. Student verified Purdue transport and the three market snapshots. "
                 "The case-specific AI challenge, independent cold run, and official Locked Changed-Input experiment remain pending.")
        st.markdown("- outputs/stage4-validation.md · Stage 4 checks and baseline\n"
                    "- outputs/stage3-validation.md · Student provider retrieval and financial audit\n"
                    "- docs/evidence-graph.md · Decision claims, sources, tests and reversal conditions")
        st.code("python -m unittest discover -s tests -v\npython -m src.integration\npython -m streamlit run app.py", language="bash")
        st.caption("After installing dependencies, the frozen calculation requires no internet, private snapshots, or keys.")
