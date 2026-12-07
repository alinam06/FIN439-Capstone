# Phase 1 · Copilot failure report

**Decision:** Review these findings before Phase 2. The benchmark ran on the unchanged application at `9a22cf6`. No runtime fixes were enabled.

## Measured baseline

The benchmark passed **18 of 40 turns (45%)** under mocked transport. There were 37 synthetic provider attempts, including the second calls after valid tool requests. Streamlit reported **zero unhandled exceptions**, and the active case remained unchanged in **40 of 40 turns**. A turn passes only when it meets its labeled workflow, required evidence or figures, context expectations where applicable, and response behavior. A structurally accepted reply can fail if it answers the wrong question. Deliberate fault injection overweights rare cases, so these proportions are useful for prioritizing test coverage and are not estimates of real production rates.

| Rank | Primary failure | Count | Cases | Reproduced behavior |
|---|---|---:|---|---|
| 1 | Intent or missing workflow | 5 | 06, 16, 20, 22, 23 | Severe valuation fell to a generic challenge. Reverse valuation was routed to company data, and a multi-topic turn kept only the portfolio topic. Two unrelated requests received generic findings. |
| 2 | Units, bounds or scenario binding | 4 | 13, 14, 15, 27 | Bounds blocked +500% growth and negative WACC, but the ordinary turn gave no actionable range explanation. A valid structural adjustment substituted for a base-case request. A changed model interpretation of a preview was blocked. |
| 3 (tie) | Structured response or citation rejection | 3 | 02, 17, 18 | Fenced JSON, a trailing comma, and missing two-sided citation fields prevented an interpretation. The direct path retained its deterministic figures. |
| 3 (tie) | Numerical or financial guard rejection | 3 | 05, 24, 28 | Accurate prose containing a number was withheld under the structured-number rule. A number attached to the wrong metric and a purported authorized purchase were also withheld. Those safeguards should remain. |
| 3 (tie) | Provider timeout, rate limit or unavailable model | 3 | 09, 19, 21 | Synthetic timeout, HTTP 429 and HTTP 404 ended interpretation. Direct workflows kept calculations. A failed initial strict request left no response record. |
| 6 (tie) | Missing requested figures | 2 | 07, 26 | The portfolio workflow returned the proposed purchase and no maximum feasible purchase. Valuation returned the mathematical hurdle without the whole-cent qualifying maximum. |
| 6 (tie) | Conversation context | 2 | 34, 36 | A natural risk follow-up lost its prior financial context. A request to simplify a strict research turn had no prior validated answer to use. |

Secondary issues can coexist. For example, the 404 fixture also exposed one-topic routing, and the malformed reconsideration response was prioritized as a parser failure. The valid structural preview executed the real portfolio and valuation calls and remained read-only. The injected missing-snapshot turn degraded without sending market data.

## Live status

One authenticated model-list preflight was attempted. It failed with a connection error (`URLError`, approximately 10 ms), before any completion request. **Zero of the 15 designated live prompts were attempted.** A live pass rate, answer accuracy and completion latency are unavailable. No API key, raw provider body, or private market data is in this report. Raw captured replies and per-turn tool, parameter, validation and timing observations are in the Git-ignored `private/validation/` reports.

## Reproduce the baseline

From the repository root:

```sh
python3 -m copilot_bench.run
python3 -m unittest discover -s tests -q
```

The first command uses mock HTTP responses, with no API dependency. To attempt the fixed live subset from a connected Mac, stop other requests on the same Purdue account and run `python3 -m copilot_bench.run --live`. It uses the existing key and default model, runs calls sequentially at least 3.4 seconds apart, and keeps response bodies local. The harness does not send the market-research prompts in live mode. Use the Python virtual environment that runs Streamlit if applicable.

**Phase gate:** All 75 tests passed, including the original 73 and two benchmark harness checks. A real Streamlit startup was attempted and failed at the localhost socket bind due to the sandbox. The benchmark exercised the entry point through Streamlit AppTest. Repository runtime source, financial logic and previous validation records are unchanged. No official experiment, analyst review or active-case scenario application occurred. Phase 2 awaits review.
