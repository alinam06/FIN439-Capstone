# Capstone submission checklist and manifest

This supporting document records rubric evidence and remediation of previous project feedback. The [root manifest](https://github.com/alinam06/FIN439-Capstone/blob/main/manifest.md) contains the official submission information, video timestamp indices and final accessibility checklist.

| **Manifest field** | **Entry** |
|---|---|
| Repository | [FIN439-Capstone](https://github.com/alinam06/FIN439-Capstone) |
| Application | [BoilerPortfolio](https://boilerportfolio-capstone.streamlit.app/) |
| Application freeze | [`5f03328`](https://github.com/alinam06/FIN439-Capstone/commit/5f03328) |
| Final submission snapshot | Refer to the root manifest for the final verified repository snapshot. |
| Load-bearing AI | [`src/ai_review.py::request_challenge`](https://github.com/alinam06/FIN439-Capstone/blob/main/src/ai_review.py#L486) |
| Written deliverables | [README](https://github.com/alinam06/FIN439-Capstone/blob/main/README.md) · [Decision memo](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/decision-memo.md) · [Validation and AI use](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/validation-and-ai-use.md) · [Launch post](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/launch-post.md) |
| Executed evidence | [January output](https://github.com/alinam06/FIN439-Capstone/blob/main/outputs/stage4-validation.md) · [Reversal and loss limits](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/advanced-decision-validation.md) · [Locked prediction](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/locked-changed-input.json) · [Locked result](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/locked-changed-input-result.json) |
| AI and external review | [Independent AI correction](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/independent-ai-review.md) · [Independent comparison](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/independent-ai-comparison.md) · [Interaction ledger](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/ai-interaction-ledger.md) · [Completed independent cold run](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/cold-run-record.md) |
| Accessibility | Refer to the final accessibility checks in the root manifest. |

## Presentation videos

| **Video** | **Assignment duration limit** | **Recording and actual duration** | **Transcript** |
|---|---|---|---|
| 1 — AI Development and Research Evolution | 6:00 | [YouTube](https://youtu.be/ej2YSz1O3Rc) · 7:12 | [Transcript](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/transcript-video-1.txt) |
| 2 — Technical Ownership and Financial Validation | 10:00 | [YouTube](https://youtu.be/l78DBUGm3m8) · 7:58 | [Transcript](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/transcript-video-2.txt) |
| 3 — Investment Committee Presentation | 8:00 | [YouTube](https://youtu.be/7lNlvzKFJoc) · 6:42 | [Transcript](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/transcript-video-3.txt) |

All three videos have been uploaded as unlisted YouTube recordings, with caption-derived transcripts stored in the repository. Video 1 exceeds its assigned duration limit by 1 minute and 12 seconds. Videos 2 and 3 meet their assigned duration limits.

Detailed timestamp indices are available in the [root manifest](https://github.com/alinam06/FIN439-Capstone/blob/main/manifest.md#videos-and-timestamp-indices). Final accessibility and transcript accuracy checks are tracked there.

## Independent cold run

On December 9, 2026, an independent classmate successfully installed, tested and launched BoilerPortfolio on macOS using Python 3.14.4 and the README instructions. The process took approximately four minutes. All tests were reported as passing, and no errors or additional assistance were reported.

The reviewer suggested adding instructions for accessing the terminal. I incorporated this feedback into the README.

The exact repository commit, individual commands, test count and numerical financial outputs were not supplied by the reviewer. The cold run supports reproducibility and usability but does not independently establish every financial result.

[Independent cold-run record](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/cold-run-record.md)

## Brightspace and frozen files

The official submission package consists of the required written deliverables, root submission manifest, repository evidence, YouTube links and transcripts. Final snapshot verification, accessibility checks and submission confirmation are tracked in the root manifest.

The original committed locked prediction and subsequent executed result are preserved separately. Editions A and B are retained for comparison rather than submitted as separate deliverables.

## Decision-ready evidence crosswalk

This crosswalk follows the Brightspace Capstone Analytic Rubric, assignment and student checklist. It identifies evidence addressing each performance category without claiming that every remaining limitation has been resolved.

| **Rubric category** | **Evidence** | **Remaining limitations or verification** |
|---|---|---|
| Problem definition and decision usefulness · 60 | The memo defines the intended committee, horizon, action, constraints, reversal conditions and separate system-use recommendation. The frozen replay and interface audit demonstrate that company valuation materially affects funded portfolio stress. The source ledger explains the fictional mandate rationale. | Actual client suitability and committee mandate approval remain unresolved. |
| Data integrity and traceability · 60 | The source ledger records provenance, information availability, units, transformations, assumptions, exclusions and redistribution boundaries. SEC facts reconcile to the engine. Later-vintage market research is separate from the January decision. | Final public snapshot and accessibility verification. Private provider data require authorized access. |
| Financial soundness and judgment · 80 | The source ledger, decision memo and executed reversal analysis reconcile valuation conventions, funding, costs, constraints and benchmarks. They distinguish the 15% valuation hurdle from the incremental stress-loss budget. | Annual loss tolerance, forward portfolio risk and return, suitability, liquidity and execution evidence remain unresolved. |
| Technical execution and usability · 60 | Pinned dependencies, credential-free setup, executable financial models and visible outputs are documented. Interface and validation tests address input rejection, provider failure and preservation of the financial case. The independent cold run was completed successfully. | The independent reviewer did not record an exact commit or numerical baseline reconciliation. Final public access requires verification. |
| Validation, sensitivity and reproducibility · 100 | The project includes 81 passing automated tests, known-answer checks, sensitivity analysis, cross-component failure tests, an official committed AI-off prediction and subsequent executed result, live and mocked AI benchmarks, an independent filing-based AI correction, a Purdue–Claude comparison and an independent cold run. | Historical AI metadata gaps, live AI reliability limitations and incomplete numerical cold-run evidence remain disclosed. |
| Professional communication · 40 | The written deliverables use consistent AI disclosures, scope, financial results and committee recommendations. Three recorded presentations, transcripts and timestamp indices are provided. | Video 1 exceeds the duration limit. Final memo pagination, transcript accuracy, accessibility and submission checks are tracked in the root manifest. |

## Project 2 feedback closure checks

| **Feedback theme** | **Capstone evidence and status** |
|---|---|
| Fictional case attribution, mandate rationale, annual loss limits and favorable sensitivity | The memo and source ledger establish ownership and explain the illustrative policy choices. The 7% objective remains aspirational. The incremental stress budget is distinguished from annual risk tolerance. The locked test and reverse DCF demonstrate favorable sensitivity and its limits. |
| Missing market data, reproducibility and broken links | The January decision uses committed sources and assumptions without requiring licensed ETF or macro data. Optional later research has separate access restrictions. An independent classmate successfully installed and launched the application. Final links and accessibility are checked through the root manifest. |
| Third-person ownership and conflicting output bases | Current narratives distinguish my financial judgment from automated calculations and Codex execution. Historical checkpoint reports preserve their original context. Classroom benchmark returns, illustrative objectives and instantaneous funded stress are separated. |
| Missing model identifiers, dates, dispositions, independent AI comparison and cold run | The interaction ledger records available model labels, dates, contributions and dispositions. Historical gaps remain explicit. The Purdue–Claude comparison preserves both responses and documents financial corrections. Independent cold-run evidence is recorded separately. |
| Missing attachments, incomplete manifest, snapshot and transcripts | The root manifest links the required written deliverables, three recordings, durations, timestamp indices and transcripts. Final snapshot verification and matching Brightspace attachments are tracked in the official submission checklist. |

## Final recommendations

**Investment:** Do not initiate the proposed Netflix position. Authorize $0 under the frozen January assumptions.

**System use:** Revise before formal approval. Permit supervised research and scenario analysis, subject to independent verification of material financial inputs and AI interpretations.

The investment committee retains responsibility for both decisions.
