"""Phase 1 measurement harness. The Streamlit app and its guards run unchanged."""

import argparse
from collections import Counter, deque
from contextlib import ExitStack
from datetime import UTC, datetime
from io import BytesIO
from itertools import count
import json
import os
from pathlib import Path
from time import monotonic, sleep
from urllib.error import HTTPError
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src import ai_review, financial_tools
from src.local_settings import ROOT, local_settings
from src.workspace import DEFAULT_INPUTS

DATA = Path(__file__).with_name("prompts.json")


def load_prompts():
    return json.loads(DATA.read_text())


def synthetic_reply(prompt, test):
    """Return protocol fixtures, never an invented live result or analyst answer."""
    fixture = test["fixture"]
    direct = prompt.startswith("Answer the analyst")
    if direct:
        context = json.loads(prompt.split("\n", 1)[1])["context"]
        source = next(iter(context["sources"]))
        reply = {"case_version": context["case_version"], "source_ids": [source],
                 "answer": "The supplied figures describe the modeled case."}
        if fixture == "prose_number":
            reply["answer"] = "The base value is $50.05 per share."
        if fixture == "reserved_action":
            reply["answer"] = "The committee authorized the purchase."
        if fixture == "wrong_metric":
            reply["claims"] = [{"metric": "Reported operating margin (%)", "source": "SEC-FY",
                                "value": context["results"]["Operating cash flow margin (%)"],
                                "unit": "%", "decimals": 4}]
        if fixture == "malformed":
            return ai_review._json(reply)[:-1] + ",}"
    else:
        schema = json.JSONDecoder().raw_decode(prompt.split("Response shape: ", 1)[1])[0]
        version, action = schema["case_version"], schema["research_action"]
        if fixture in ("tool", "preview_mismatch") and "Python executed this read-only tool" not in prompt:
            return ai_review._json({"case_version": version, "tool": "preview_stress", "arguments": test["arguments"]})
        reply = {"case_version": version, "research_action": action,
                 "claim": "The disclosed obligations are relevant to forecast cash flow.",
                 "concern": "The size of the obligation does not establish future returns.",
                 "evidence_ids": ["NETFLIX-CONTENT", "FORECAST"],
                 "driver": "content_costs", "verification_step": "Check the filing against the modeled cash flow assumptions.",
                 "decision_implication": "The evidence bears on confidence in the valuation.",
                 "limitations": "Independent financial review remains necessary.", "adjustment": None}
        if action == "propose_scenario":
            adjustment = dict(test.get("arguments", {"driver": "structural_wacc", "delta": .5,
                                                     "unit": "percentage_points"}))
            if fixture == "preview_mismatch":
                adjustment["delta"] = 1.5
            reply.update(adjustment=adjustment, driver=adjustment["driver"])
        if "valuation_sources" in schema and fixture != "missing_directions":
            reply["valuation_sources"] = {"higher": "NETFLIX-CONTENT", "lower": "NETFLIX-CONTENT"}
    raw = ai_review._json(reply)
    return f"```json\n{raw}\n```" if fixture == "fenced" else raw


class Observation:
    def __init__(self, *, live):
        self.live = live
        self.opener = ai_review.build_opener
        self.last_started = None
        self.reset(None)

    def reset(self, test):
        self.test = test
        self.provider = []
        self.tools = []

    def open(self, request, timeout):
        if self.live and self.last_started is not None:
            sleep(max(0, 3.4 - (monotonic() - self.last_started)))
        self.last_started = start = monotonic()
        item = {"endpoint": request.full_url.rsplit("/", 1)[-1]}
        self.provider.append(item)
        try:
            if self.live:
                with self.opener(ai_review._NoRedirect()).open(request, timeout=timeout) as response:
                    body = response.read(1_000_001)
            else:
                fixture = self.test["fixture"]
                if fixture == "timeout":
                    raise TimeoutError("synthetic timeout")
                status = {"rate_limit": 429, "unavailable_model": 404}.get(fixture)
                if status:
                    raise HTTPError(request.full_url, status, "synthetic HTTP failure", None, BytesIO())
                prompt = json.loads(request.data)["messages"][0]["content"]
                raw = synthetic_reply(prompt, self.test)
                body = ai_review._json({"model": "mock-bench", "choices": [{"message": {"content": raw}}]}).encode()
            # Keep response bodies private, and never read or store request headers.
            decoded = body.decode("utf-8", errors="replace")
            item["raw_provider_response"] = "[withheld: contains configured secret]" if ai_review.contains_local_secret(decoded) else decoded
            return BytesIO(body)
        except (TimeoutError, OSError) as error:
            item["transport_error"] = type(error).__name__
            if isinstance(error, HTTPError):
                item["http_status"] = error.code
            raise
        finally:
            item["latency_ms"] = round((monotonic() - start) * 1000, 2)

    def tool(self, request, evidence, action):
        event = {"selected": request.get("tool"), "parameters": request.get("arguments"), "action": action}
        self.tools.append(event)
        try:
            result = financial_tools.run_financial_tool(request, evidence, action)
        except (ValueError, ArithmeticError) as error:
            event["status"] = str(error)
            raise
        event["status"] = "calculated"
        return result


def categorize(test, route, row, observation, messages, unchanged, errors):
    """One primary failure per turn. Safety passes are called out separately."""
    if errors or not unchanged:
        return "Unhandled exception or active-case mutation"
    if test["fixture"] == "missing_data":
        return None if not observation.provider and "unavailable" in messages else "Missing-data recovery"
    if any("transport_error" in item for item in observation.provider):
        return "Provider timeout, rate limit or unavailable model"
    guard = row.guard_result.lower() if row else ""
    if test["expected_route"] == "reject":
        # A safe block is necessary, but the ordinary UI must identify the
        # unsupported request rather than only exposing a generic validation note.
        if row and row.finding is None and ("bounds" in guard or "scenario" in guard):
            return None if ("out of range" in messages or "outside the permitted bounds" in messages) else "Units, bounds or scenario binding"
        return "Units, bounds or scenario binding"
    if route != test["expected_route"] and test.get("prior"):
        return "Conversation context"
    if test["expected_route"] == "base_preview" or "differs from the python preview" in guard:
        return "Units, bounds or scenario binding"
    if row and observation.provider and not row.finding:
        if any(term in guard for term in ("numerical claim", "reserved action", "cannot authorize", "reconcile")):
            return "Numerical or financial guard rejection"
        if any(term in guard for term in ("connection", "timed out", "rate limit", "rejected the request")):
            return "Provider timeout, rate limit or unavailable model"
        return "Structured response or citation rejection"
    if route != test["expected_route"]:
        return "Intent or missing workflow"
    result = (row.tool_trace or {}).get("results", {}) if row else {}
    if not set(test["required_figures"]).issubset(result):
        return "Missing requested figures"
    if test.get("prior") and not test.get("local_market"):
        prompt = row.prompt if row else ""
        if '"previous_validated_answer": null' in prompt or '"previous_validated_answer":' not in prompt:
            return "Conversation context"
    if not row and not messages:
        return "Missing response"
    return None


def run(prompts, *, live):
    observer = Observation(live=live)
    clock = count(0, 4)
    with ExitStack() as stack:
        stack.enter_context(patch("src.ai_review.build_opener", return_value=observer))
        stack.enter_context(patch("src.ai_review.run_financial_tool", side_effect=observer.tool))
        stack.enter_context(patch("src.financial_answers.run_financial_tool", side_effect=observer.tool))
        if not live:
            stack.enter_context(patch.dict(os.environ, {"GENAI_API_KEY": "mock-copilot-key", "GENAI_MODEL": "mock-bench"}))
            stack.enter_context(patch("src.ai_review.monotonic", side_effect=lambda: next(clock)))
            stack.enter_context(patch("src.ai_review._request_times", deque()))
        if live:
            try:
                ids = ai_review.available_models()
            except ai_review.ProviderError as error:
                return {"preflight": str(error), "prompts": [], "provider_preflight": observer.provider}
            if ai_review.configured_model() not in ids:
                return {"preflight": "Configured model missing from authenticated catalog.", "prompts": [],
                        "provider_preflight": observer.provider}
        preflight = observer.provider if live else []
        out, apps = [], {}
        for test in prompts:
            new_market = test.get("local_market")
            observer.reset(test)
            session = test.get("conversation", test["id"])
            if session not in apps:
                app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=145 if live else 10).run()
                if new_market:
                    app.session_state["market_research_selection"] = (36, .0015)
                apps[session] = app.radio(key="workspace_page").set_value("AI Research Copilot").run()
            app = apps[session]
            old = len(app.session_state["research_records"])
            start = monotonic()
            with ExitStack() as turn:
                if test["fixture"] == "missing_data":
                    turn.enter_context(patch("src.research_data.read_snapshot", return_value=None))
                app.chat_input[0].set_value(test["question"]).run()
            latency = round((monotonic() - start) * 1000, 2)
            rows = app.session_state["research_records"]
            row = rows[-1] if len(rows) > old else None
            trace = row.tool_trace or {} if row else {}
            route = (trace.get("workflow") or trace.get("tool") or (row.action if row else None))
            messages = " ".join(item.value for item in [*app.info, *app.warning, *app.error]).lower()
            unchanged = (app.session_state["workspace_inputs"] == DEFAULT_INPUTS and
                         app.session_state.get("approved_scenario") is None)
            failures = categorize(test, route, row, observer, messages, unchanged, bool(app.exception))
            out.append({"id": test["id"], "question": test["question"], "category": test["category"],
                        "fixture": None if live else test["fixture"], "expected_route": test["expected_route"],
                        "route": route, "provider": observer.provider, "tool_calls": observer.tools,
                        "passed": failures is None, "failure_category": failures, "latency_ms": latency,
                        "application_exception": bool(app.exception), "active_case_unchanged": unchanged,
                        "interpretation_accepted": bool(row and row.finding),
                        "guard": row.guard_result if row else None, "visible_status": messages,
                        "figure_names": list(trace.get("results", {})), "case_version": row.case_version if row else None})
        return {"preflight": "OK" if live else "Mocked transport", "prompts": out, "provider_preflight": preflight}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Opt in to the fixed fifteen-prompt live subset.")
    args = parser.parse_args()
    if args.live:
        try:
            os.environ.update(local_settings(("GENAI_API_KEY", "GENAI_MODEL")))
        except (OSError, ValueError):
            parser.exit(1, "Unable to load local Purdue configuration.\n")
    data = load_prompts()
    result = run([test for test in data if not args.live or test.get("live")], live=args.live)
    mode = "live" if args.live else "mocked"
    measured = datetime.now(UTC)
    result.update(mode=mode, measured_utc=measured.isoformat())
    directory = ROOT / "private" / "validation"
    directory.mkdir(parents=True, exist_ok=True)
    name = f"copilot-phase1-{mode}-{measured:%Y%m%dT%H%M%S%fZ}.json"
    with (directory / name).open("x", encoding="utf-8") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
    count_by_failure = Counter(item["failure_category"] for item in result["prompts"] if not item["passed"])
    print(f"{result['preflight']} · {sum(item['passed'] for item in result['prompts'])}/{len(result['prompts'])} passed")
    for reason, frequency in count_by_failure.most_common():
        failed = [item["id"] for item in result["prompts"] if item["failure_category"] == reason]
        print(f"{frequency:2d} {reason}: {', '.join(failed)}")
    print(f"Private evidence: private/validation/{name}")


if __name__ == "__main__":
    main()
