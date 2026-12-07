"""Streamlit controls for the case-bound research workflow."""

from dataclasses import asdict, replace
from datetime import UTC, datetime
from html import escape
import json
import os

import streamlit as st

from src.integration import ValuationInputs
from copilot.routing import infer_action, route_question
from src.presentation import conversation_message, figures, insight
from src.financial_answers import (FOLLOW_UP, TITLES, complete_answer, financial_results, prepare_answer, workflow)

from src.ai_review import (
    ACTIONS, ProviderError, ReviewRecord, _timestamp, apply_approved_scenario, available_models, build_prompt,
    configured_model, correct_citation_placement, import_blocked_turn, import_manual_response, prepare_evidence_packet, preview_scenario, record_disposition,
    request_challenge, research_question, system_review_ready,
)

LABELS = {
    "challenge_assumptions": "Challenge assumptions",
    "missing_evidence": "Find missing evidence or a contradiction",
    "propose_scenario": "Propose a financial scenario",
}


SOURCE_TITLES = {
    "ALPHA": "Alpha Vantage monthly adjusted prices",
    "SEC-TRENDS": "Netflix annual report: comparative financial statements",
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
    ("Challenge the valuation", "Challenge the Netflix valuation. Give a credible case for both higher and lower value from the approved evidence."),
    ("Explore downside", "What if severe-case WACC rises by one percentage point?"),
)


def infer_research_action(question, *, scenario_allowed=True):
    return infer_action(question, scenario_allowed=scenario_allowed)


def _prior_text(row):
    if not row or not row.finding:
        return None
    if answer := row.finding.get("answer"):
        return answer
    return " ".join(row.finding[key] for key in ("claim", "concern", "decision_implication"))


def _notice(evidence, question, route, message, thread):
    return ReviewRecord(evidence["case_version"], "challenge_assumptions", "calculation_only", "", _timestamp(),
                        "", "", evidence, None, "Scenario bounds or input require review." if route == "reject" else message,
                        question=question, conversation=thread, tool_trace={"workflow": route, "notice": message})


def research_copilot(evidence, baseline_version, policy, *, market_context=None):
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
    model_choice = state.get("copilot_model")
    model_options = ({"selected_model": model_choice}
                     if model_choice in state.get("purdue_models", ()) else {})
    fallback = state.get("copilot_fallback")
    if fallback in state.get("purdue_models", ()) and fallback != (model_choice or configured_model()):
        model_options["fallback_model"] = fallback
    market = market_context is not None
    lead, control = st.columns([3, 1])
    with lead:
        if market:
            st.caption(f"Historical performance · {market_context[1]['ALPHA']['period']}")
        elif active:
            st.caption("January case with approved stress comparison")
        else:
            st.caption("Company results, valuation and portfolio impact")
    with control:
        if st.button("New chat"):
            latest = max([thread, state.get("latest_research_thread", 1), *(row.conversation for row in records)])
            state.latest_research_thread = state.research_thread = latest + 1
            st.rerun()

    if market and st.button("Return to January decision research"):
        state.pop("market_research_selection", None)
        st.rerun()
    permit_market = market and st.checkbox(
        "I have permission to send these calculated market summaries to Purdue",
        help="Only aggregate results and source metadata are sent. Raw price snapshots stay on this computer.")
    for index, row in enumerate(records):
        if row.conversation == thread and bool(
                row.tool_trace and row.tool_trace.get("workflow") == "market") == market:
            _render_turn(row, index, records, events, evidence, baseline_version, policy, market_context=market_context)
    if not key_present:
        st.info("Purdue is offline. You can still ask for financial figures or use manual research.")
    chosen = None
    if state.get("research_topic") and not market:
        if st.button("Investigate from the committee briefing", type="secondary"):
            chosen = state.pop("research_topic")
    suggestions = (("Compare returns and risk", "How did adding Netflix change historical return and risk?"),) if market else SUGGESTIONS
    shortcuts = st.columns(len(suggestions))
    for column, (label, suggestion) in zip(shortcuts, suggestions):
        if column.button(label):
            chosen = suggestion
    question = st.chat_input("Ask a question or follow up about Netflix", max_chars=600, key=f"chat-{thread}")
    if incoming := (question or chosen):
        name = None
        try:
            cleaned = research_question(incoming)
            if cleaned:
                history = _history(records, version, thread)
                state[f"manual-draft-{version}-{thread}"] = cleaned
                prior = next((row for row in reversed(records)
                              if row.conversation == thread and row.case_version == version and
                              not (row.tool_trace and row.tool_trace.get("notice")) and
                              bool(row.tool_trace and row.tool_trace.get("workflow") == "market") == market
                              and (not market or row.tool_trace.get("sources") == market_context[1])), None)
                route = route_question(cleaned, evidence, market=market, prior=prior, override=override,
                                       scenario_allowed=not active)
                name = route.workflow
                if name in {"decline", "reject"}:
                    records.append(_notice(evidence, cleaned, name, route.notice, thread))
                    st.rerun()
                if name not in ACTIONS:
                    try:
                        values, sources = financial_results(name, evidence, topics=route.topics,
                                                           parameters=route.arguments, market_context=market_context)
                    except (ValueError, ArithmeticError) as error:
                        detail = ("The purchase and its fees exceed available funding."
                                  if "cannot fund" in str(error) else
                                  "Check the proposed values. Long-run growth must be below the discount rate, "
                                  "and the scenario must remain within the model’s financial limits.")
                        records.append(_notice(evidence, cleaned, "reject", detail, thread))
                        st.rerun()
                    prior_trace = prior.tool_trace or {} if prior else {}
                    previous = (_prior_text(prior) if route.follow_up and prior and prior.route in {"purdue_api", "manual"}
                                and prior_trace.get("results") == values and prior_trace.get("sources") == sources else None)
                    row = prepare_answer(evidence, cleaned, name, values, sources, previous=previous,
                                         conversation=thread, topics=route.topics, parameters=route.arguments)
                    if key_present and (not market or permit_market):
                        with st.spinner("Interpreting the financial results"):
                            row = complete_answer(row, recover=True, **model_options)
                    elif market and not permit_market:
                        row = replace(row, guard_result="Market results are local. Purdue has not received them.")
                    records.append(row)
                    st.rerun()
                elif key_present:
                    with st.spinner("Asking Purdue GenAI Studio"):
                        previous = _prior_text(prior) if route.follow_up else None
                        records.append(request_challenge(evidence, name, question=cleaned, history=history,
                                                         conversation=thread, previous=previous, recover=True,
                                                         expected_driver=route.arguments.get("driver"), **model_options))
                    state.purdue_completion_received = True
                    st.rerun()
                else:
                    st.caption("Your question is ready under Advanced and audit → Manual research.")
        except ProviderError as error:
            timed_out = "timed out" in str(error).lower()
            st.error("Purdue timed out. Previous answers and calculations are still available." if timed_out else
                     "Purdue could not complete the research request. Previous answers and calculations are still available.")
            if name == "missing_evidence":
                st.write("Current open requirements from the financial case")
                for item in evidence["evidence"]["GAPS"]["items"]:
                    st.write(item)
            else:
                st.caption("Use the financial pages for current results, or try manual research in Advanced and audit.")
            state.last_copilot_provider_error = str(error)
        except ValueError:
            st.error("This question could not be processed. Remove sensitive details and ask about the active financial case.")

    _advanced(evidence, records, thread, actions, approach_key, active, key_present, market=market)
    return system_review_ready(records, version, parent)


def _history(records, version, thread):
    return tuple(row.question for row in records if row.case_version == version and row.conversation == thread
                 and row.finding is not None and row.question
                 and not (row.tool_trace and row.tool_trace.get("workflow") == "market"))[-3:]


def _advanced(evidence, records, thread, actions, approach_key, active, key_present, *, market=False):
    state = st.session_state
    version = evidence["case_version"]
    with st.expander("Advanced and audit"):
        sources, connection, manual, archive = st.tabs(
            ["Financial sources used", "Provider connection", "Manual research", "Research records"]
        )
        with sources:
            st.caption(f"Source version {version[:12]}. Updated market data stays out of the January decision. Same-case follow-ups can use the preceding verified interpretation.")
            st.json(evidence)
            st.download_button("Download financial sources", json.dumps(evidence, indent=2, ensure_ascii=False),
                               "boilerportfolio-evidence.json", "application/json")
        with connection:
            model = configured_model()
            st.caption("Purdue GenAI Studio · " + ("Credential configured" if key_present else "Credential missing"))
            live = [row for row in records if row.route == "purdue_api"]
            st.caption(f"Last completion: {live[-1].model} · {live[-1].recorded_at_utc}" if live else
                       "No Purdue completion received in this session.")
            st.caption("Purdue allows twenty requests per minute per account.")
            if last_error := state.get("last_copilot_provider_error"):
                st.caption(f"Last technical error: {last_error}")
            if st.button("Check Purdue connection and list model IDs", disabled=not key_present):
                try:
                    ids = available_models()
                except ProviderError as error:
                    st.error(str(error))
                else:
                    state.purdue_models = ids
                    state.purdue_model_list_at = datetime.now(UTC).isoformat(timespec="seconds")
                    for key in ("copilot_model", "copilot_fallback"):
                        if state.get(key) not in ids:
                            state.pop(key, None)
                    if ids:
                        st.success("Authenticated model list received.")
                    else:
                        st.warning("Purdue returned no model IDs for this account.")
            if ids := state.get("purdue_models", ()):
                st.selectbox("Purdue model", (None, *ids), key="copilot_model", width=340,
                             format_func=lambda value: value or
                             (f"Configured default · {model}" if model in ids else "Use configured default"))
                st.selectbox("Optional fallback model", (None, *ids), key="copilot_fallback", width=340,
                             format_func=lambda value: value or "No fallback")
                if model not in ids and state.get("copilot_model") is None:
                    st.caption("The configured default was absent from the last model list. Choose a listed model to use this session.")
            else:
                st.caption("Check the connection to enable model selection. Until then, the configured default applies.")
        with manual:
            if market:
                st.caption("The market comparison stays local unless you authorize sharing its summary. "
                           "Manual research below uses only the January decision evidence.")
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
    st.text(f"AI verification result: {row.guard_result}")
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


def _render_turn(row, index, records, events, evidence, baseline_version, policy, *, market_context=None):
    with conversation_message("user"):
        _message(row.question or LABELS[row.action])
    with conversation_message("assistant"):
        if row.tool_trace and row.tool_trace.get("notice"):
            st.info(row.tool_trace["notice"])
            return
        if row.route == "purdue_api":
            st.caption(f"Purdue GenAI Studio · {row.model}")
        direct = bool(row.tool_trace and "workflow" in row.tool_trace)
        if market_context and direct and row.tool_trace.get("sources") != market_context[1]:
            st.caption("This answer uses a previous historical research window.")
        if direct:
            _direct_result(row, index, records, evidence)
        else:
            if row.tool_trace and (result := row.tool_trace.get("result")):
                with st.expander("Scenario or financial calculation"):
                    st.caption("Read-only result for this question. The active case is unchanged.")
                    for label, value in result.items():
                        if isinstance(value, (float, int)):
                            st.text(f"{label}: {value:,.2f}")
                        elif isinstance(value, list):
                            st.text(f"{label}: " + ("; ".join(value) if value else "None"))
                        else:
                            st.text(f"{label}: {value}")
            if row.route != "purdue_api":
                st.caption("Imported research archive" if row.route == "imported_archive" else "Manually supplied research")
            if row.finding:
                directions = row.finding.get("valuation_sources")
                st.markdown("**Higher-value case**" if directions else "**Answer**")
                if directions:
                    st.caption(SOURCE_TITLES[directions["higher"]])
                _message(row.finding["claim"])
                if directions:
                    st.markdown("**Lower-value case**")
                    st.caption(SOURCE_TITLES[directions["lower"]])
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
        _numeric_verification(row, direct)
        if row.case_version != evidence["case_version"]:
            st.warning("This answer is from a prior case. Review and scenario approval are unavailable here.")
        elif row.route == "imported_archive" and row.finding:
            st.info("Archived for evidence. It does not count as a live review or allow a scenario change.")
        elif row.finding and not (direct and row.tool_trace["workflow"] == "market"):
            with st.expander("Analyst review"):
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


def _numeric_verification(row, direct):
    if not row.finding:
        st.caption("AI claims are unverified. Any visible financial results come from the calculation engine.")
        return
    checked = row.finding.get("verified_claims", [])
    metrics = row.evidence["evidence"].get("CASE-METRICS", {}).get("metrics", {})
    references = []
    for key in row.finding.get("fact_refs", ()):
        value, unit, source, label = metrics[key]
        references.append({"Metric": label, "Reported or modeled": (
            "Reported financial fact" if source == "SEC-FY" else "Observed market reference" if source == "MARKET"
            else "Policy assumption" if source == "POLICY" else "Model calculation"),
            "Verified value": f"{value:,.8g} {unit}", "Source": source})
    for item in checked:
        references.append({"Metric": item["metric"], "Reported or modeled": item["class"],
                           "Verified value": f"{item['claim']} (source: {item['value']:,.8g} {item['unit']})",
                           "Source": item["source"]})
    if references:
        with st.expander(f"Numerical verification · {len(references)} matched"):
            st.caption(f"Case version {row.case_version}. Values and sources matched. "
                       "Independent review still determines whether the interpretation is financially correct.")
            st.dataframe(references, hide_index=True, width="stretch")
    elif direct:
        st.caption("Figures come from the model or cited filing. The AI supplied interpretation only.")


KEY_FIGURES = {
    "decision": ("Historical close (USD/share)", "Base value (USD/share)", "Valuation upside (%)", "Approved investment (USD)"),
    "valuation": ("Historical close (USD/share)", "Base value (USD/share)", "Valuation upside (%)",
                  "Highest qualifying whole-cent price (USD/share)"),
    "portfolio": ("Reference stress loss (USD)", "Proposed stress loss (USD)",
                  "Additional loss under stress (USD)", "Allowed additional stress loss (USD)"),
    "company": ("Reported revenue (USD millions)", "Reported operating margin (%)",
                "Operating cash flow (USD millions)", "Operating cash flow margin (%)"),
}


def result_text(label, value):
    if isinstance(value, (list, tuple)):
        return " · ".join(value) or "None"
    if type(value) is bool:
        return "Yes" if value else "No"
    if isinstance(value, (int, float)):
        if label.endswith(" (%)"):
            return f"{value:,.2f}%"
        if label.endswith(" (percentage points)"):
            return f"{value:+,.4f} pp"
        if label.endswith(" (USD millions)"):
            return f"${value:,.2f}M"
        if label.endswith(" (USD/share)"):
            precision = 4 if label == "Price that would meet the valuation hurdle (USD/share)" else 2
            return f"${value:,.{precision}f} per share"
        return f"${value:,.2f}"
    return value


def answer_summary(workflow, values):
    if workflow == "multi":
        parts = []
        for domain, metric in (("company", "Reported operating margin (%)"), ("valuation", "Base value (USD/share)"),
                               ("portfolio", "Proposed stress loss (USD)")):
            if metric in values:
                part = answer_summary(domain, values)
                if part:
                    parts.append(part)
        return " ".join(parts) or "Review the calculated results for each financial topic."
    if workflow == "reverse_valuation":
        return (f"{values['Reverse valuation status']}. At the current quote, the hurdle requires "
                f"${values['Required intrinsic value (USD/share)']:,.2f} per share.")
    if workflow == "base_preview":
        return (f"Base value changes from ${values['Current base value (USD/share)']:,.2f} to "
                f"${values['Preview base value (USD/share)']:,.2f} per share. The active case is unchanged.")
    if workflow == "preview_stress":
        return (f"Severe-case value changes from ${values['Current structural value (USD/share)']:,.2f} to "
                f"${values['Preview structural value (USD/share)']:,.2f} per share. The active case is unchanged.")
    if workflow == "decision" and "Maximum risk-compatible purchase (USD)" in values:
        return (f"Under the modeled portfolio limits, the maximum purchase is "
                f"${values['Maximum risk-compatible purchase (USD)']:,.2f}. This sizing estimate carries no trade approval.")
    if workflow == "company":
        return (f"Netflix reported a {values['Reported operating margin (%)']:.2f}% operating margin. "
                f"Operating cash flow was {values['Operating cash flow margin (%)']:.2f}% of revenue.")
    if workflow == "valuation":
        gap = values["Valuation upside (%)"]
        direction = "above" if gap >= 0 else "below"
        return f"The base valuation is {abs(gap):.2f}% {direction} the historical close."
    if workflow in {"decision", "portfolio"}:
        added = values["Additional loss under stress (USD)"]
        budget = values["Allowed additional stress loss (USD)"]
        stress = (f"The proposal adds ${added:,.2f} of loss under stress against a ${budget:,.2f} limit."
                  if added else "The proposal adds no modeled loss under this stress.")
        if workflow == "portfolio":
            return stress
        decision = ("Do not initiate a position." if values["Approved investment (USD)"] == 0 else
                    "Review the approved allocation.")
        screen = (" The valuation requirement fails." if not values["Valuation requirement met"] else "")
        return f"{decision}{screen} {stress}"
    benchmark = values.get("60/40 VT/LQD proxy · annualized return (%)")
    proposal = values.get("Proposed Netflix investment · annualized return (%)")
    if benchmark is not None and proposal is not None:
        return (f"The proposed allocation returned {proposal:.2f}% annualized versus {benchmark:.2f}% for the proxy "
                "over the selected historical window.")
    return "The proposed allocation comparison is unavailable for this historical window."


def _direct_result(row, index, records, evidence):
    trace = row.tool_trace
    workflow_name = trace["workflow"]
    values = trace["results"]
    previous = next((item for item in reversed(records[:index])
                     if item.conversation == row.conversation and item.case_version == row.case_version and
                     bool(item.tool_trace and item.tool_trace.get("workflow") == "market") ==
                     (workflow_name == "market")), None)
    same_results = bool(FOLLOW_UP.search(row.question) and previous and previous.tool_trace and
                        previous.tool_trace.get("results") == values and
                        previous.tool_trace.get("sources") == trace["sources"])
    st.markdown(f"**{TITLES[workflow_name]}**")
    if not same_results or not row.finding:
        insight(answer_summary(workflow_name, values))
    if row.finding:
        _message(row.finding["answer"])
        st.caption("AI interpretation · Awaiting independent verification" if row.disposition == "pending"
                   else "AI interpretation · Analyst review recorded")
    else:
        if row.route == "calculation_only":
            st.caption("Market results are local. Purdue has not received them." if workflow_name == "market" and
                       row.guard_result.startswith("Market results are local") else
                       "AI interpretation is unavailable. The financial figures below come from the calculation.")
        else:
            st.caption("The AI interpretation could not be verified. The financial figures below remain available.")
    if not same_results:
        keys = (tuple(values)[:4] if "Maximum risk-compatible purchase (USD)" in values else
                KEY_FIGURES.get(workflow_name, tuple(values)[:4]))
        figures([(key.split(" (")[0], result_text(key, values[key])) for key in keys if key in values])
    else:
        st.caption("Uses the same figures and sources as the preceding answer.")
    with st.expander("Full financial results"):
        st.dataframe([{"Measure": label, "Result": result_text(label, value)} for label, value in values.items()],
                     hide_index=True, width="stretch")
    with st.expander("Supporting sources"):
        for key, source in trace["sources"].items():
            label = SOURCE_TITLES.get(key, key)
            if row.finding and key in row.finding["evidence_ids"]:
                label += " · cited by AI"
            if source.get("source"):
                st.link_button(label, source["source"])
            else:
                st.write(label)
            for field in ("period", "locator", "convention", "stress_convention"):
                if source.get(field):
                    st.caption(source[field])
    if not row.finding and row.case_version == evidence["case_version"] and trace["workflow"] != "market":
        with st.expander("Use manual interpretation"):
            st.caption("Copy the exact prompt from Validation and original response.")
            with st.form(f"manual-interpretation-{index}"):
                model = st.text_input("Actual provider and model")
                raw = st.text_area("Genuine response to this exact prompt")
                confirmed = st.checkbox("I used this exact prompt and pasted genuine AI output.")
                if st.form_submit_button("Verify manual interpretation"):
                    if confirmed and model.strip() and raw.strip():
                        records.append(complete_answer(row, raw=raw, model=model.strip()))
                        st.rerun()
                    else:
                        st.error("Enter the genuine response and provider, then confirm how you obtained it.")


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
