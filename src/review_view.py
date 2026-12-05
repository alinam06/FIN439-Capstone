"""Streamlit controls for the case-bound research workflow."""

from dataclasses import asdict
from datetime import UTC, datetime
from html import escape
import json
import os
import re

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


SOURCE_TITLES = {
    "SEC-FY": "Netflix FY2025 annual report",
    "NETFLIX-CONTENT": "Netflix annual report: content commitments",
    "NETFLIX-BRAZIL": "Netflix annual report: non-income taxes",
    "NETFLIX-LETTER": "Netflix shareholder letter",
    "MARKET": "Historical Netflix closing price",
    "FORECAST": "Forecast assumptions",
    "BRIDGE": "Valuation calculation",
    "POLICY": "Investment requirements",
    "PORTFOLIO": "Portfolio calculation",
    "GAPS": "Evidence still needed",
    "CASE-METRICS": "Financial figures used",
}
SUGGESTIONS = (
    ("Earnings quality", "What do reported operating income and cash flow say about earnings quality?"),
    ("Investment barriers", "Which investment requirements are not met, and what evidence is missing?"),
    ("Explore downside", "What if forecast growth slows? Propose a downside scenario to test."),
)


def infer_research_action(question, *, scenario_allowed=True):
    """Route explicit scenario requests and evidence questions without a provider call."""
    if scenario_allowed and re.search(
        r"\b(what if|scenario(?:s)?|sensitivity|stress[ -]test|simulate)\b", question, re.I
    ):
        return "propose_scenario"
    if re.search(r"\b(missing|contradiction|contradict(?:s|ory)?|unverified|evidence gap)\b", question, re.I):
        return "missing_evidence"
    return "challenge_assumptions"


def research_copilot(evidence, baseline_version, policy):
    state = st.session_state
    records = state.setdefault("research_records", [])
    events = state.setdefault("research_events", [])
    version = evidence["case_version"]
    active = state.get("approved_scenario")
    parent = baseline_version if active is not None else None
    thread = state.setdefault("research_thread", 1)
    actions = [action for action in ACTIONS if not active or action != "propose_scenario"]
    approach_key = f"approach-{version}-{thread}"
    override = state.get(approach_key, "auto")
    key_present = bool(os.getenv("GENAI_API_KEY", "").strip())
    lead, control = st.columns([3, 1])
    with lead:
        scope = "January case with approved stress scenario" if active else "January 23, 2026 historical case"
        st.caption(f"Netflix · {scope}")
        st.write("Ask about Netflix, its valuation, or whether the proposed investment meets your requirements.")
    with control:
        if st.button("New chat", width="stretch"):
            latest = max([thread, state.get("latest_research_thread", 1), *(row.conversation for row in records)])
            state.latest_research_thread = state.research_thread = latest + 1
            st.rerun()

    for index, row in enumerate(records):
        if row.conversation == thread:
            _render_turn(row, index, records, events, evidence, baseline_version, policy)
    if not key_present:
        st.info("Purdue is offline. You can still inspect financial sources or prepare a question for manual research.")
    chosen = None
    if state.get("research_topic"):
        if st.button("Investigate from the committee briefing", type="secondary"):
            chosen = state.pop("research_topic")
    shortcuts = st.columns(3)
    for column, (label, suggestion) in zip(shortcuts, SUGGESTIONS, strict=True):
        if column.button(label, width="stretch"):
            chosen = suggestion
    question = st.chat_input("Ask a question or follow up about Netflix", max_chars=600, key=f"chat-{thread}")
    if incoming := (question or chosen):
        try:
            cleaned = research_question(incoming)
            if cleaned:
                action = override if override in actions else infer_research_action(cleaned, scenario_allowed=not active)
                history = _history(records, version, thread)
                state[f"manual-draft-{version}-{thread}"] = cleaned
                if key_present:
                    with st.spinner("Asking Purdue GenAI Studio"):
                        records.append(request_challenge(evidence, action, question=cleaned, history=history, conversation=thread))
                    state.purdue_completion_received = True
                    st.rerun()
                else:
                    st.caption("Your question is ready under Advanced and audit → Manual research.")
        except (ProviderError, ValueError) as error:
            st.error(str(error))
            st.caption("Previous answers are still available. You can try again or use manual research.")

    _advanced(evidence, records, thread, actions, approach_key, active, key_present)
    return system_review_ready(records, version, parent)


def _history(records, version, thread):
    return tuple(row.question for row in records if row.case_version == version and row.conversation == thread
                 and row.finding is not None and row.question)[-3:]


def _advanced(evidence, records, thread, actions, approach_key, active, key_present):
    state = st.session_state
    version = evidence["case_version"]
    with st.expander("Advanced and audit"):
        sources, connection, manual, archive = st.tabs(
            ["Financial sources used", "Provider connection", "Manual research", "Research records"]
        )
        with sources:
            st.caption(f"Source version {version[:12]}. Later-market data and prior AI text stay out of the January prompt.")
            st.json(evidence)
            st.download_button("Download financial sources", json.dumps(evidence, indent=2, ensure_ascii=False),
                               "boilerportfolio-evidence.json", "application/json")
        with connection:
            model = configured_model()
            listed = model in state.get("purdue_models", ())
            st.caption(f"Purdue GenAI Studio · {model if model == 'gpt-oss:120b' or listed else 'configured account model'} · "
                       f"Credential {'configured' if key_present else 'missing'}")
            live = [row for row in records if row.route == "purdue_api"]
            st.caption(f"Session Purdue response received at {live[-1].recorded_at_utc}." if live else
                       "No Purdue response received in this session.")
            st.caption("The app permits up to twenty provider attempts per rolling minute.")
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
        with manual:
            override = st.selectbox("Research approach (optional)", ("auto", *actions),
                                    format_func=lambda value: "Choose automatically" if value == "auto" else LABELS[value],
                                    key=approach_key)
            st.caption("The app sends what-if and scenario questions to scenario analysis, missing-evidence questions to "
                       "evidence review, and other questions to assumption review. Remove an active scenario before proposing another.")
            question = st.text_input("Question for manual research", max_chars=600, key=f"manual-draft-{version}-{thread}")
            try:
                question = research_question(question)
                action = override if override in actions else infer_research_action(question, scenario_allowed=not active)
                history = _history(records, version, thread)
                prompt = build_prompt(evidence, action, question=question, history=history)
            except ValueError as error:
                st.warning(str(error))
                prompt = None
            if prompt is not None:
                st.caption("Copy the exact prompt before using it with your research provider.")
                st.code(prompt, language="text", wrap_lines=True)
                st.download_button("Download exact manual prompt", prompt, "boilerportfolio-prompt.txt")
            with st.form(f"manual-{version}-{thread}", clear_on_submit=True):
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
        with archive:
            if records:
                index = st.selectbox("Inspect a saved answer", range(len(records) - 1, -1, -1),
                                     format_func=lambda i: f"{i + 1} · {records[i].question or LABELS[records[i].action]}")
                selected = records[index]
                _technical_record(selected)
                if selected.conversation != thread and st.button("Open this conversation"):
                    state.research_thread = selected.conversation
                    st.rerun()
            uploaded = st.file_uploader("Private review log", type="json", key="blocked-turn-archive")
            if st.button("Open blocked turn", disabled=uploaded is None):
                try:
                    records.append(import_blocked_turn(uploaded.getvalue(), evidence, thread))
                except (ValueError, UnicodeError) as error:
                    st.error(str(error))
                else:
                    st.rerun()
            if records:
                export = {"records": [asdict(item) for item in records], "events": state.research_events}
                st.download_button("Download private review log", json.dumps(export, indent=2, ensure_ascii=False),
                                   "boilerportfolio.ai-review.json", "application/json")


def _technical_record(row):
    st.caption(f"{row.route} · {row.model} · {row.recorded_at_utc}")
    st.text(f"AI response validation: {row.guard_result}")
    for correction in getattr(row, "normalization", ()):
        st.text(correction)
    st.caption("Original response")
    st.code(row.raw_response, language="text", wrap_lines=True)
    st.caption("Exact prompt")
    st.code(row.prompt, language="text", wrap_lines=True)
    st.caption("Financial sources sent")
    st.json(row.evidence)
    if row.tool_trace:
        st.caption("Full financial tool transcript")
        st.json(row.tool_trace)


def _message(paragraph):
    """Wrap plain research prose without rendering untrusted Markdown or links."""
    st.html(f'<p style="white-space:pre-wrap;overflow-wrap:anywhere">{escape(paragraph)}</p>')


def _render_turn(row, index, records, events, evidence, baseline_version, policy):
    with st.chat_message("user"):
        _message(row.question or LABELS[row.action])
    with st.chat_message("assistant"):
        if row.tool_trace and (result := row.tool_trace.get("result")):
            with st.expander("Python calculation", expanded=True):
                st.caption("Read-only result for this question. The active case is unchanged.")
                for label, value in result.items():
                    if isinstance(value, (float, int)):
                        st.text(f"{label}: {value:,.2f}")
                    elif isinstance(value, list):
                        st.text(f"{label}: " + ("; ".join(value) if value else "None"))
                    else:
                        st.text(f"{label}: {value}")
        st.caption("Purdue research" if row.route == "purdue_api" else
                   "Imported research archive" if row.route == "imported_archive" else "Manually supplied research")
        if row.finding:
            st.markdown("**Answer**")
            _message(row.finding["claim"])
            _message(row.finding["concern"])
            for key, title in (("decision_implication", "Why it matters"), ("limitations", "What we still don't know"),
                               ("verification_step", "Suggested next step")):
                st.markdown(f"**{title}**")
                _message(row.finding[key])
            for metric in row.finding.get("fact_refs", []):
                value, unit, _, label = row.evidence["evidence"]["CASE-METRICS"]["metrics"][metric]
                formatted = f"${value:,.2f}" if unit in ("USD", "USD/share", "USD millions") else f"{value:,.2f}%"
                suffix = {"USD/share": " per share", "USD millions": " million"}.get(unit, "")
                st.text(f"{label}: {formatted}{suffix}")
            st.caption("Passed automated checks. Financial conclusions still need independent analyst review.")
            with st.expander("Supporting sources"):
                for key in row.finding["evidence_ids"]:
                    item = row.evidence["evidence"][key]
                    title = SOURCE_TITLES.get(key, key)
                    if item.get("source"):
                        st.link_button(title, item["source"])
                    else:
                        st.write(title)
                    for label in ("period", "observation", "locator"):
                        if label in item:
                            st.caption(item[label])
        else:
            st.warning("This answer could not be validated. Review and scenario approval are unavailable for this answer.")
        if row.case_version != evidence["case_version"]:
            st.warning("This answer is from a prior case. Review and scenario approval are unavailable here.")
        elif row.route == "imported_archive" and row.finding:
            st.info("Archived for evidence. It does not count as a live review or allow a scenario change.")
        elif row.finding:
            with st.expander("Review AI findings"):
                _record_review(row, index, records, events, evidence, baseline_version, policy)
        elif "is a metric ID" in row.guard_result:
            if st.button("Correct source references", key=f"correct-citations-{index}"):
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
        with st.expander("Validation and original response", expanded=False):
            _technical_record(row)


def _record_review(row, index, records, events, evidence, baseline_version, policy):
    state = st.session_state
    st.write(f"Review status — {row.disposition}")
    if row.analyst_note:
        st.write(row.analyst_note)
    with st.form(f"review-{index}"):
        disposition = st.selectbox("Review decision", ("unresolved", "accepted", "corrected", "rejected"),
                                   format_func={"unresolved": "Needs more checking", "accepted": "Accept the finding",
                                                "corrected": "Record a correction", "rejected": "Reject the finding"}.get)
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
        with st.expander("Preview the scenario", expanded=row.disposition == "accepted"):
            try:
                _, proposed, result = preview_scenario(row, evidence, policy)
            except (ValueError, ArithmeticError) as error:
                st.warning(str(error))
            else:
                current = evidence["evidence"]["BRIDGE"]["valuation"]["cases"][-1]["value_per_share"]
                current_pnl = evidence["evidence"]["PORTFOLIO"]["stress"][-1]["incremental_pnl"]
                left, right = st.columns(2)
                left.metric("Value per share under stress", f"${proposed.cases[-1].value_per_share:.2f}",
                            f"${proposed.cases[-1].value_per_share-current:+.2f}")
                proposed_loss = max(0., -result.stress[-1].incremental_pnl)
                current_loss = max(0., -current_pnl)
                right.metric("Additional loss under stress", f"${proposed_loss:,.2f}",
                             f"${proposed_loss-current_loss:+,.2f}", delta_color="inverse")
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
