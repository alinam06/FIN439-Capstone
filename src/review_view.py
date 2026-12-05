"""Streamlit controls for the case-bound research workflow."""

from dataclasses import asdict
from datetime import UTC, datetime
import json
import os

import streamlit as st

from src.integration import ValuationInputs

from src.ai_review import (
    ACTIONS, ProviderError, apply_approved_scenario, available_models, build_prompt,
    configured_model, correct_citation_placement, import_blocked_turn, import_manual_response, prepare_evidence_packet, preview_scenario, record_disposition,
    request_challenge, research_question, system_review_ready,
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
    thread = state.setdefault("research_thread", 1)
    headline, control = st.columns([2.2, 1])
    with headline:
        st.caption(f"Netflix · {scope} · Evidence {version[:12]}")
        st.write("Purdue GenAI Studio · Frozen SEC filing, January reference price, valuation and funded risk")
    with control:
        if st.button("New conversation", width="stretch"):
            state.research_thread += 1
            st.rerun()
    key_present = bool(os.getenv("GENAI_API_KEY", "").strip())
    model = configured_model()
    session_verified = model in state.get("purdue_models", ())
    st.caption(f"Model: {model if (model == 'gpt-oss:120b' or session_verified) else 'configured account model'} · "
               f"Credential {'configured' if key_present else 'missing'}")
    live_records = [row for row in records if row.route == "purdue_api"]
    if live_records:
        st.success(f"Session received a Purdue completion at {live_records[-1].recorded_at_utc}. Guard results are shown with each response.")
    else:
        st.caption("No Purdue completion received in this session. Stage 3B authenticated connectivity was independently recorded.")
    with st.expander("Provider connection"):
        st.caption("The account model list is checked only on request. Up to twenty API attempts per rolling minute in this app process.")
        if st.button("Check Purdue connection and list model IDs", disabled=not key_present):
            try:
                ids = available_models()
                if ids:
                    state.purdue_models = ids
                    state.purdue_model_list_at = datetime.now(UTC).isoformat(timespec="seconds")
                    st.success("Authenticated model list received.")
                    st.caption("The configured model is listed." if model in ids else "The configured model is absent from this list.")
                else:
                    st.warning("Purdue returned no model IDs for this account.")
            except ProviderError as error:
                st.error(str(error))

    actions = [action for action in ACTIONS if not active or action != "propose_scenario"]
    action_key, question_key = f"action-{version}-{thread}", f"question-{version}-{thread}"

    def suggest(value, mode):
        state[question_key] = value
        state[action_key] = mode

    shortcuts = st.columns(3)
    shortcuts[0].button("Filing & earnings quality", on_click=suggest,
                        args=("What do reported operating income and cash flow say about earnings quality?", "challenge_assumptions"))
    shortcuts[1].button("What blocks the position?", on_click=suggest,
                        args=("Which valuation or portfolio constraint blocks the proposed direct exposure, and what is missing?", "missing_evidence"))
    if not active:
        shortcuts[2].button("Explore downside", on_click=suggest,
                            args=("Which bounded downside driver should the committee test first and why?", "propose_scenario"))

    action = st.selectbox("Research action", actions, format_func=LABELS.get, key=action_key)
    question = st.text_input("Ask about the active financial case", max_chars=600, key=question_key,
                             placeholder="What would change the view on Netflix operating leverage?",
                             help="Use public case information. Do not enter secrets or private personal information.")
    history = tuple(row.question for row in records
                    if row.case_version == version and row.conversation == thread and row.finding is not None and row.question)[-3:]
    try:
        question = research_question(question)
        prompt = build_prompt(evidence, action, question=question, history=history)
    except ValueError as error:
        st.warning(str(error))
        prompt = None
    with st.expander("Approved evidence and exact prompt"):
        st.caption("The packet contains reconciled public SEC figures and deterministic case results. Later-vintage prices, private snapshots, and prior AI text stay out of the prompt.")
        st.json(evidence)
        if prompt is not None:
            st.code(prompt, language="text")
            st.download_button("Download exact prompt", prompt, "boilerportfolio-prompt.txt")
        st.download_button("Download evidence packet", json.dumps(evidence, indent=2, ensure_ascii=False),
                           "boilerportfolio-evidence.json", "application/json")
    if st.button("Request Purdue research", type="primary", disabled=not key_present or prompt is None):
        try:
            with st.spinner("Waiting for Purdue GenAI Studio"):
                records.append(request_challenge(evidence, action, question=question, history=history, conversation=thread))
            state.purdue_completion_received = True
            st.rerun()
        except (ProviderError, ValueError) as error:
            st.error(str(error))
            st.caption("The financial case and earlier research are available. Manual fallback uses the same exact prompt.")

    with st.expander("Manual fallback"):
        st.write("Run the exact prompt in an actual GenAI service. Paste its unedited output and enter the exposed provider and model.")
        with st.form(f"manual-{version}-{action}-{thread}", clear_on_submit=True):
            manual_model = st.text_input("Provider and actual model ID")
            raw = st.text_area("Genuine raw AI response")
            genuine = st.checkbox("I used this exact prompt and pasted genuine AI output.")
            if st.form_submit_button("Validate manual response", disabled=prompt is None):
                try:
                    records.append(import_manual_response(evidence, action, raw, manual_model, genuine=genuine,
                                                          question=question, history=history, conversation=thread))
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.rerun()

    with st.expander("Open a blocked research turn"):
        st.caption("Load the latest blocked Purdue turn from an exported review log for this exact case. "
                   "Archived turns do not count as live calls and cannot apply a scenario.")
        uploaded = st.file_uploader("Private review log", type="json", key="blocked-turn-archive")
        if st.button("Open blocked turn", disabled=uploaded is None):
            try:
                records.append(import_blocked_turn(uploaded.getvalue(), evidence, thread))
            except (ValueError, UnicodeError) as error:
                st.error(str(error))
            else:
                st.rerun()
    if records:
        _review_finding(records, events, evidence, baseline_version, policy, thread)
    return system_review_ready(records, version, parent)


def _review_finding(records, events, evidence, baseline_version, policy, thread):
    version = evidence["case_version"]
    st.subheader("Research conversation")
    options = [i for i in reversed(range(len(records))) if records[i].conversation == thread]
    if st.checkbox("Show archived conversations"):
        options = list(reversed(range(len(records))))
    if options:
        with st.expander("Conversation timeline"):
            for position in reversed(options):
                previous = records[position]
                st.caption(f"Turn {position + 1} · {previous.disposition} · {previous.recorded_at_utc}")
                st.text(previous.question or LABELS[previous.action])
                if previous.finding:
                    st.text(previous.finding["claim"])
        index = st.selectbox("Research turn", options, format_func=lambda i:
                             f"{i + 1} · {records[i].question or LABELS[records[i].action]} · "
                             f"{'current case' if records[i].case_version == version else 'prior case'}")
        row = records[index]
        with st.chat_message("user"):
            st.text(row.question or LABELS[row.action])
        with st.chat_message("assistant"):
            st.caption(f"AI interpretation · {row.route} · {row.model} · {row.recorded_at_utc}")
            if row.finding:
                if row.finding.get("insufficient_evidence"):
                    st.warning("Insufficient case evidence for a supported answer or scenario.")
                st.subheader(row.finding["claim"])
                st.text(row.finding["concern"])
                for key, title in (("decision_implication", "Decision implications"), ("limitations", "Evidence limits"),
                                   ("verification_step", "Analyst verification")):
                    st.markdown(f"**{title}**")
                    st.text(row.finding[key])
                if proposal := row.finding["adjustment"]:
                    st.caption(f"Proposed {proposal['driver'].replace('_', ' ')}: {proposal['delta']:+.2f} percentage points")
                for metric in row.finding.get("fact_refs", []):
                    value, unit, source, label = row.evidence["evidence"]["CASE-METRICS"]["metrics"][metric]
                    st.text(f"{label}: {value:,.2f} {unit} · {source}")
            else:
                st.warning("Unverified response. Review and scenario approval are blocked.")
                with st.expander("Read original unverified output", expanded=True):
                    st.code(row.raw_response, language="text", wrap_lines=True)
            st.caption(f"Guard result — {row.guard_result}")
        if getattr(row, "normalization", ()):
            st.caption("Citation handling: " + " ".join(row.normalization))
        with st.expander("Original response, cited sources, and exact sent prompt"):
            st.code(row.raw_response, language="text", wrap_lines=True)
            if row.finding:
                for key in row.finding["evidence_ids"]:
                    item = row.evidence["evidence"][key]
                    st.caption(f"{key} · {item['class']}")
                    if item.get("source"):
                        st.link_button(f"Open source for {key}", item["source"])
                    st.json(item)
            st.code(row.prompt, language="text")
        if row.case_version != version:
            st.warning("This record applies to a prior case. It cannot be approved or applied here.")
        elif row.finding and row.route != "imported_archive":
            _record_review(row, index, records, events, evidence, baseline_version, policy)
        elif row.finding:
            st.info("Archive replay passed the guard. It remains historical evidence without live review or scenario privileges.")
        elif "is a metric ID" in row.guard_result:
            if st.button("Correct citation placement", key=f"correct-citations-{index}"):
                try:
                    corrected = correct_citation_placement(row, evidence)
                except ValueError as error:
                    st.error(str(error))
                else:
                    records[index] = corrected
                    events.append({"record": index + 1, "event": "exact_citation_correction",
                                   "at": datetime.now(UTC).isoformat(timespec="seconds"),
                                   "changes": corrected.normalization})
                    st.rerun()
    else:
        st.caption("This conversation has no turns yet. Previous conversations are still in the research log.")
    export = {"records": [asdict(item) for item in records], "events": events}
    st.download_button("Download private review log", json.dumps(export, indent=2, ensure_ascii=False),
                       "boilerportfolio.ai-review.json", "application/json")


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
    if row.finding["adjustment"] is not None:
        with st.expander("Deterministic scenario preview", expanded=row.disposition == "accepted"):
            try:
                _, proposed, result = preview_scenario(row, evidence, policy)
            except (ValueError, ArithmeticError) as error:
                st.warning(str(error))
            else:
                current = evidence["evidence"]["BRIDGE"]["valuation"]["cases"][-1]["value_per_share"]
                current_pnl = evidence["evidence"]["PORTFOLIO"]["stress"][-1]["incremental_pnl"]
                left, right = st.columns(2)
                left.metric("Structural intrinsic value · preview", f"${proposed.cases[-1].value_per_share:.2f}",
                            f"${proposed.cases[-1].value_per_share-current:+.2f}")
                right.metric("Incremental structural P&L · preview", f"${result.stress[-1].incremental_pnl:,.2f}",
                             f"${result.stress[-1].incremental_pnl-current_pnl:+,.2f}")
                st.caption("Preview only. Record independent verification and acceptance before applying the scenario.")
    if row.finding["adjustment"] is not None and row.disposition == "accepted" and row.source_verified:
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
