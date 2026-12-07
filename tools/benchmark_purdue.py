"""Run a small, sequential comparison against the authenticated Purdue model list."""

import argparse
from datetime import UTC, datetime
import json
import os
from pathlib import Path
from statistics import median
from time import perf_counter

from src.ai_review import (
    ProviderError, available_models, build_prompt, call_purdue, contains_local_secret, validate_response,
)
from src.financial_answers import financial_results, prepare_answer, validate_interpretation
from src.local_settings import ROOT, local_settings
from src.workspace import calculate_case

QUESTIONS = (
    ("decision", "Why aren't we investing in Netflix?",
     "Explain the shortfall against the upside hurdle and the additional loss budget. The price threshold only clears valuation."),
    ("company", "What do Netflix's operating margin and operating cash flow tell us?",
     "Distinguish reported operating profitability from cash generation. Historical margins do not imply forecast cash conversion."),
    ("portfolio", "How much downside does the proposed position add?",
     "Compare the reference and proposed stress losses, the funding sale and fee, and the additional loss versus budget."),
    ("portfolio", "Explain that in simpler terms.",
     "Restate the additional modeled loss and what it means. Preserve the stress-versus-forecast distinction."),
    ("challenge", "Challenge one material assumption underlying the Netflix valuation using the filing.",
     "Identify a specific disclosure, the model assumption it challenges, and an independent way to verify the concern."),
)
FOLLOW_UP_CONTEXT = (
    "Adding Netflix raises the modeled stress loss after funding and trading costs. "
    "That increase exceeds the additional loss budget under the specified shocks."
)


def benchmark_cases(case):
    for index, (workflow, question, checks) in enumerate(QUESTIONS):
        if workflow == "challenge":
            yield workflow, question, checks, build_prompt(case.evidence, "challenge_assumptions", question=question), None
        else:
            results, sources = financial_results(workflow, case.evidence)
            row = prepare_answer(case.evidence, question, workflow, results, sources,
                                 previous=FOLLOW_UP_CONTEXT if index == 3 else None)
            yield workflow, question, checks, row.prompt, row


def evaluate(models, case):
    cases = list(benchmark_cases(case))
    results = []
    # Put each prompt through all models before moving on to the next. This
    # keeps the time-of-day comparison close and the prompt byte-identical.
    for workflow, question, checks, prompt, row in cases:
        for model in models:
            result = {"requested_model": model, "served_model": None, "question": question,
                      "workflow": workflow, "prompt": prompt, "review_check": checks,
                      "expected_figures": row.tool_trace["results"] if row else None,
                      "completion_received": False, "validated": False, "raw": None, "finding": None,
                      "human_score": {"financial_accuracy": None, "numerical_grounding": None,
                                      "conversational_quality": None, "instruction_following": None}}
            start = perf_counter()
            try:
                raw, served = call_purdue(prompt, selected_model=model)
            except ProviderError as error:
                result["status"] = str(error)
                result["completion_seconds"] = None
            else:
                result["completion_seconds"] = round(perf_counter() - start, 3)
                result["completion_received"] = True
                result["served_model"] = served
                if contains_local_secret(raw):
                    result["status"] = "Response withheld because it may contain private information."
                else:
                    result["raw"] = raw
                    try:
                        result["finding"] = (validate_interpretation(raw, row) if row else
                                             validate_response(raw, case.evidence, "challenge_assumptions"))
                    except ValueError as error:
                        result["status"] = str(error)
                    else:
                        result["validated"] = True
                        result["status"] = "Automated verification passed"
            results.append(result)
            print(f"{model} | {workflow} | {result['status']}", flush=True)
            if not result["completion_received"] and any(
                    message in result["status"] for message in
                    ("rate limit", "empty response", "connection failed", "denied access")):
                print("Stopped early. The partial comparison will be saved.", flush=True)
                return results
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="List authenticated model IDs without running completions.")
    mode.add_argument("--models", nargs=3, metavar="ID", help="Run exactly three distinct authenticated model IDs.")
    args = parser.parse_args()
    try:
        os.environ.update(local_settings(("GENAI_API_KEY", "GENAI_MODEL")))
        available = available_models()
    except (OSError, ValueError, ProviderError) as error:
        parser.exit(1, f"Purdue model list unavailable. {error if isinstance(error, ProviderError) else 'Check local configuration.'}\n")
    if args.list:
        print("\n".join(available) if available else "Purdue returned no accessible model IDs.")
        return
    if len(set(args.models)) != 3 or any(model not in available for model in args.models):
        parser.error("Choose three distinct exact IDs from the authenticated list. Use --list to display them.")
    case = calculate_case()
    run_at = datetime.now(UTC)
    results = evaluate(args.models, case)
    for model in args.models:
        rows = [row for row in results if row["requested_model"] == model]
        times = [row["completion_seconds"] for row in rows if row["completion_received"]]
        print(f"{model}: {sum(row['validated'] for row in rows)}/{len(rows)} validated; "
              f"median completion {f'{median(times):.2f}s' if times else 'unavailable'}")
    directory = ROOT / "private" / "validation"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"purdue-model-benchmark-{run_at:%Y%m%dT%H%M%S%fZ}.json"
    with path.open("x", encoding="utf-8") as handle:
        json.dump({"run_at_utc": run_at.isoformat(), "case_version": case.version,
                   "available_ids": available, "results": results}, handle, ensure_ascii=False, indent=2)
    print(f"Private comparison saved to {Path('private/validation') / path.name}")


if __name__ == "__main__":
    main()
