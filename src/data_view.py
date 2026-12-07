"""Explicit provider refresh, validation evidence, and case portability."""

import streamlit as st

from src import research_data
from src.presentation import panel
from src.locked_view import locked_record_view
from src.provider_state import load_provider_snapshots, monthly_coverage_status, status_rows
from src.workspace import calculate_case, export_case, restore_case
from src.workspace_views import table

DATASETS = ("NFLX", "VT", "LQD", "sec-nflx")
def provider_status(snapshots):
    state = st.session_state
    table(status_rows(state.get("research_records", ()), state.get("purdue_model_list_at"), snapshots=snapshots),
          Source=st.column_config.LinkColumn("Source", display_text="Open source"))


def cached_coverage(snapshots, invalid):
    rows = []
    for dataset in DATASETS:
        snapshot = snapshots[dataset]
        if dataset in invalid:
            st.warning(f"{dataset}: private snapshot is incompatible.")
        if snapshot is None:
            rows.append({"Dataset": dataset, "Classification": "Historical research",
                         "Observations": "—", "Retrieved UTC": "—",
                         "Coverage status": "Invalid local cache" if dataset in invalid else "Unavailable"})
            continue
        if dataset == "sec-nflx":
            rows.append({"Dataset": "Netflix 10-K", "Classification": "Reported annual USD facts",
                         "Observations": f"{len(snapshot['facts'])} FY2025 facts · accession {snapshot['accession']}",
                         "Retrieved UTC": snapshot["retrieved_at"]})
        else:
            months = snapshot["months"]
            rows.append({"Dataset": dataset, "Classification": "Observed adjusted/raw USD monthly closes",
                         "Observations": f"{len(months)} · {months[0]['date']} – {months[-1]['date']}",
                         "Retrieved UTC": snapshot["retrieved_at"],
                         "Coverage status": monthly_coverage_status(months[-1]["date"])})
    table(rows)
    if not any(snapshots.values()):
        st.info("No local provider snapshots available. The frozen January case runs offline.")


def data_validation(case, restore):
    providers, files, evidence, locked = st.tabs(["Sources & refresh", "Case files", "Validation", "Locked Changed-Input Record"])
    with providers:
        snapshots, invalid = load_provider_snapshots()
        with panel("source-status", "Financial sources and AI access",
                   "The January decision uses frozen inputs. Updated research uses private local downloads."):
            provider_status(snapshots)
        with st.expander("Coverage and retrieval dates", expanded=True):
            cached_coverage(snapshots, invalid)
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
        st.subheader("Reproduce and verify the decision")
        st.write("Frozen January 23, 2026 decision with offline source inputs. Student verified Purdue transport and the three market snapshots. "
                 "A case-specific Purdue response is archived. Independent analyst review, the cold run, and the official Locked Changed-Input experiment remain pending.")
        st.markdown("- outputs/stage4-validation.md · Stage 4 checks and baseline\n"
                    "- outputs/stage3-validation.md · Student provider retrieval and financial audit\n"
                    "- docs/evidence-graph.md · Decision claims, sources, tests and reversal conditions\n"
                    "- docs/december-7-validation.md · Financial answers, UI checks, and remaining live verification")
        st.code("python -m unittest discover -s tests -v\npython -m src.integration\npython -m streamlit run app.py", language="bash")
        st.caption("After installing dependencies, the frozen calculation requires no internet, private snapshots, or keys.")
    with locked:
        locked_record_view(calculate_case())
