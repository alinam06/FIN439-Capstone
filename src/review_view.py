"""Streamlit controls for the case-bound research workflow."""

from dataclasses import asdict
from datetime import UTC, datetime
import json
import os

import streamlit as st

from src.integration import ValuationInputs

from src.ai_review import (
    ACTIONS, ProviderError, apply_approved_scenario, available_models, build_prompt,
    import_manual_response, prepare_evidence_packet, record_disposition, request_challenge, system_review_ready,
)

LABELS = {
    "challenge_assumptions": "Challenge assumptions",
    "missing_evidence": "Find missing evidence or a contradiction",
    "propose_scenario": "Propose a financial scenario",
}


def research_copilot(evidence, baseline_version, policy):
    state = st.session_state
    records = state.setdefault("research_records", [])
    events = state.setdefault("research_events", [])
    version = evidence["case_version"]
    active = state.get("approved_scenario")
    parent = baseline_version if active is not None else None
    scope = "Analyst-approved stress comparison" if active else "Historical base case"
    st.caption(f"NFLX · {scope} · Case {version[:12]}")
    key_present = bool(os.getenv("GENAI_API_KEY", "").strip())
    model = os.getenv("GENAI_MODEL", "").strip()
    st.caption("Generative AI provider: Purdue GenAI Studio. Financial data: frozen historical evidence in this case.")
    if model and model != os.getenv("GENAI_API_KEY", "").strip() and model in state.get("purdue_models", ()):
        st.caption(f"Session-verified model: {model}")
    elif model == "gpt-oss:120b":
        st.caption("Configured model: gpt-oss:120b")
    st.write(f"Purdue key {'configured' if key_present else 'missing'}. "
             f"Model ID {'configured' if model else 'missing'}.")
    if state.get("purdue_completion_received"):
        st.caption("This session received a Purdue completion. Inspect its guard results below.")
    else:
        st.caption("A live Purdue completion has not been verified in this session.")
    if st.button("Check Purdue connection and list model IDs", disabled=not key_present):
        try:
            ids = available_models()
            if ids:
                state.purdue_models = ids
                st.success("Purdue returned account model IDs. This checks account access.")
                st.code("\n".join(ids))
                if model and model not in ids:
                    st.warning("The configured model did not appear in the account list.")
            else:
                st.warning("Purdue returned no model IDs for this account.")
        except ProviderError as error:
            st.error(str(error))
            st.caption("The financial case remains available. Manual fallback uses the same evidence packet.")

    actions = [action for action in ACTIONS if not active or action != "propose_scenario"]
    action = st.selectbox("Research action", actions, format_func=LABELS.get, key=f"action-{version}")
    prompt = build_prompt(evidence, action)
    with st.expander("Review approved evidence and exact prompt"):
        st.json(evidence)
        st.code(prompt, language="text")
        st.download_button("Download exact prompt", prompt, "boilerportfolio-prompt.txt")
        st.download_button("Download evidence packet", json.dumps(evidence, indent=2, ensure_ascii=False),
                           "boilerportfolio-evidence.json", "application/json")
    if st.button("Request Purdue research", disabled=not (key_present and model)):
        try:
            with st.spinner("Waiting for Purdue GenAI Studio"):
                records.append(request_challenge(evidence, action))
            state.purdue_completion_received = True
            st.rerun()
        except (ProviderError, ValueError) as error:
            st.error(str(error))
            st.caption("The financial case and any prior review records remain available. Use manual fallback if needed.")

    with st.expander("Manual fallback"):
        st.write("Run the exact prompt in an actual GenAI service. Paste its unedited output and enter the exposed provider and model.")
        with st.form(f"manual-{version}-{action}", clear_on_submit=True):
            manual_model = st.text_input("Provider and actual model ID")
            raw = st.text_area("Genuine raw AI response")
            genuine = st.checkbox("I used this exact prompt and pasted genuine AI output.")
            if st.form_submit_button("Validate manual response"):
                try:
                    records.append(import_manual_response(evidence, action, raw, manual_model, genuine=genuine))
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.rerun()

    if records:
        _review_finding(records, events, evidence, baseline_version, policy)
    ready = system_review_ready(records, version, parent)
    return ready


def _review_finding(records, events, evidence, baseline_version, policy):
    version = evidence["case_version"]
    index = st.selectbox("Research record", range(len(records) - 1, -1, -1),
                         format_func=lambda i: f"{i + 1} · {LABELS[records[i].action]} · {records[i].route} · "
                                               f"{'current' if records[i].case_version == version else 'prior case'}")
    row = records[index]
    st.write(f"Route {row.route} · Model {row.model} · Recorded {row.recorded_at_utc}")
    st.write(f"Guard result — {row.guard_result}")
    with st.expander("Original AI output"):
        st.code(row.raw_response, language="text")
    if row.finding:
        st.json(row.finding)
        with st.expander("Sources cited by this finding"):
            st.json({key: row.evidence["evidence"][key] for key in row.finding["evidence_ids"]})
    if row.case_version != version:
        st.warning("This record applies to a prior case. It cannot be approved or applied here.")
    elif row.finding:
        _record_review(row, index, records, events, evidence, baseline_version, policy)
    export = {"records": [asdict(item) for item in records], "events": events}
    st.download_button("Download private review log", json.dumps(export, indent=2, ensure_ascii=False),
                       "boilerportfolio.ai-review.json", "application/json")
    st.caption("Review records are held in this session. Download the log before closing it and inspect it before sharing.")


def _record_review(row, index, records, events, evidence, baseline_version, policy):
    state = st.session_state
    st.write(f"Analyst disposition — {row.disposition}")
    if row.analyst_note:
        st.write(row.analyst_note)
    with st.form(f"review-{index}"):
        disposition = st.selectbox("Disposition", ("unresolved", "accepted", "corrected", "rejected"))
        note = st.text_area("Document the source check, correction, rejection, or remaining issue")
        verified = st.checkbox("I independently checked the material source interpretation and financial relevance.")
        if st.form_submit_button("Record analyst review"):
            try:
                records[index] = record_disposition(row, evidence, disposition, note, source_verified=verified)
            except ValueError as error:
                st.error(str(error))
            else:
                saved = records[index]
                events.append({"record": index + 1, "event": "analyst_review", "at": saved.reviewed_at_utc,
                               "disposition": saved.disposition, "note": saved.analyst_note,
                               "source_verified": saved.source_verified})
                st.rerun()
    if row.action == "propose_scenario" and row.disposition == "accepted" and row.source_verified:
        if st.button("Approve and run this scenario", key=f"apply-{index}"):
            try:
                adjustment, packet, result = apply_approved_scenario(row, evidence, policy)
            except (ValueError, ArithmeticError) as error:
                st.error(str(error))
            else:
                inputs = ValuationInputs(**evidence["evidence"]["FORECAST"]["valuation_inputs"])
                updated = prepare_evidence_packet(packet, policy, result, adjustment, inputs)
                state.approved_scenario = {"parent": baseline_version, "adjustment": adjustment}
                events.append({"record": index + 1, "event": "scenario_executed", "source_case": row.case_version,
                               "result_case": updated["case_version"], "at": datetime.now(UTC).isoformat(timespec="seconds"),
                               "adjustment": adjustment, "result_evidence": updated})
                st.rerun()
