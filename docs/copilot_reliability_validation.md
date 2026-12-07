# Copilot reliability upgrade validation

Local branch `copilot-reliability-upgrade`. Runtime baseline `7e15056`. The recoverable tag `pre-copilot-upgrade` still points to `9a22cf6`.

## Runtime changes

- `copilot/registry.py` holds supported tools, read-only boundaries, parameter limits, and sources. The old `src/financial_tools.py` delegates to it. Former tool descriptions and parameter dispatch were moved into the registry. The risk-compatible maximum and reverse valuation use the existing decision engines. Current portfolio rows and the filed statement trend moved from the reply assembler into registered results.
- `copilot/routing.py` selects one or more registered workflows, clarifies uncertain inputs, and keeps explicit scenarios bound to their requested assumptions. Numeric previews run separately from the active case. An alternate investment assumption must use clear absolute units or an unambiguous signed change. Nothing gets clamped.
- `copilot/recovery.py`, `src/ai_review.py`, and `src/financial_answers.py` preserve original replies, normalize only wrapper or punctuation defects, and allow a bounded formatting correction. Known short transient failures can retry. An alternate model must be selected from the authenticated catalog. A long account rate-limit interval ends the request instead of retrying early. Validation, evidence citations, and scenario approval remain in place.
- `src/review_view.py` uses these paths inside the existing chat and audit surfaces. It gives useful deterministic figures after eligible failures, includes previous validated context when case and data scope still match, and labels older results. `src/numeric_evidence.py` recognizes the units and approved sources for the new modeled outputs.
- No individual registry or guard disable switch is provided. For the exact Phase 1 runtime, locally check out `7e15056`. To run this release without AI, use the offline launch command. Leave **Optional fallback model** at **No fallback** to disable model switching.

## Original 40-turn scoring

The original runner, fixtures, prompts, and scoring are byte-for-byte unchanged. The baseline was 18/40. The upgraded runtime scored **31/40**. Both runs had zero unhandled exceptions and preserved the active case on all 40 turns. Median mocked per-turn AppTest timing was 10.11 ms before and 10.57 ms after. These are harness times, not Purdue response times.

| Original primary category | Before | After | Remaining IDs |
|---|---:|---:|---|
| Intent or missing workflow | 5 | 0 | — |
| Units, bounds, or scenario binding | 4 | 2 | 15, 27 |
| Structured response or citation rejection | 3 | 1 | 18 |
| Numerical or financial guard rejection | 3 | 3 | 05, 24, 28 |
| Provider timeout, rate limit, or unavailable model | 3 | 3 | 09, 19, 21 |
| Missing requested figures | 2 | 0 | — |
| Conversation context | 2 | 0 | — |
| **Total failures** | **22** | **9** | |

## Separate user-facing review

This review of the mock observations does not change the original score.

- **25 completed financial or research responses**, including case 15, which calculates the requested base preview. The original Phase 1 scorer unconditionally classifies that case as a scenario mismatch even when the preview is now available.
- **9 useful recoveries**, including two repaired JSON responses, a missing-market-data explanation, and six turns where the application withheld an interpretation or the provider failed. Correct financial figures or the existing requirements remained available. These are not nine successful AI completions.
- **5 appropriate rejections**, including two unrelated questions, two clearly invalid changes, and case 27, where the provider tried to substitute a different change after the structural preview. The already calculated preview remained available in the turn. Scenario approval stayed unavailable.
- **1 unresolved requested answer**, case 18. The mock omits required two-sided citations on both attempts, so the app withholds the challenge. No two-sided interpretation was shown.

This gives **39 of 40 useful or appropriately rejected mock outcomes** under the separate review. The unmodified benchmark score remains **77.5%**. Neither measure establishes production reliability.

## Gates and local execution

- **81 automated tests passed.** All original test cases were retained. The Phase 1 harness test now expects the repaired behavior for fenced output and verifies that malformed scenario parameters are blocked before calling a financial tool. The baseline runner still scores cases exactly as it did in Phase 1. Added 31 unseen/paraphrased questions, authorization and bounds checks, correction lineage, provider retry and selection checks, and an isolated scenario follow-up.
- The January baseline reconciled to **$50.05** base value, **−$183,613.40** additional structural P&L, and **0% authorization**. All seven pages rendered through Streamlit AppTest with no key or snapshots. A real Streamlit launch was attempted and blocked at the localhost socket bind by the sandbox.
- The authenticated Purdue catalog attempt failed before any completion, so **0 of 15 live prompts were attempted**. No live success rate or financial-accuracy result is available. The UI records the served model after a completion, and the benchmark's private responses contain the provider's returned model field when present.
- The locked experiment was not run. No analyst verification was invented. The financial engines, frozen case, provider integrations, prior evidence, and original project repositories were preserved.

From the repository root, launch the live app with `python3 -m src.local_settings` or offline with `python3 -m streamlit run app.py`. In the live app, use **Research Copilot → Advanced and audit → Provider connection** to check authenticated models and select a primary or optional alternate.

```sh
python3 -m unittest discover -s tests -q
python3 -m copilot_bench.run
python3 -m copilot_bench.run --live
```

Use the interpreter that runs Streamlit. Leave other Purdue activity idle when starting the live run. To use a different authenticated ID for the terminal benchmark, set `GENAI_MODEL='exact-authenticated-id'` before the live command. The terminal harness keeps at least 3.4 seconds between provider requests and writes raw responses and observations to Git-ignored `private/validation/`. Independently inspect interpretations and sources before using them in the capstone record.
