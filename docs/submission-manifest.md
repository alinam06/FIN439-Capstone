# Capstone submission checklist and manifest

Working rubric and remediation checklist. The [root manifest](../manifest.md) is the submission draft. I will fill pending fields from the final repository, actual recordings and independent reviewer evidence.

| Manifest field | Entry |
|---|---|
| Repository | [FIN439-Capstone](https://github.com/alinam06/FIN439-Capstone) |
| Application | [BoilerPortfolio](https://boilerportfolio-capstone.streamlit.app/) |
| Application freeze | [`5f03328`](https://github.com/alinam06/FIN439-Capstone/commit/5f03328) |
| Final submission snapshot | Pending. Capture the exact commit containing the submitted documents, transcripts and evidence. Pin repository links to that commit. |
| Load-bearing AI | [`src/ai_review.py::request_challenge`](../src/ai_review.py#L486) |
| Written deliverables | [README](../README.md) · [Decision memo](decision-memo.md) · [Validation and AI use](validation-and-ai-use.md) · [Launch post](launch-post.md) |
| Executed evidence | [Visible January output](../outputs/stage4-validation.md) · [Reversal and loss limits](advanced-decision-validation.md) · [Locked prediction](locked-changed-input.json) · [Locked result](locked-changed-input-result.json) |
| AI and external review | [Independent AI correction](independent-ai-review.md) · [Comparison draft](independent-ai-comparison.md) · [Interaction ledger](ai-interaction-ledger.md) · [Cold run pending](validation-and-ai-use.md#independent-readme-only-cold-run--pending) |
| Logged-out checks | Pending. Test repository files, deployed application, three YouTube links and their transcript links. Confirm instructional-team access if using restricted repository access. |

| Video | Assignment content and cap | Actual title, link and duration | Timestamp index, transcript and access |
|---|---|---|---|
| 1 | How I built it with AI, ≤6:00. Open with the AI-use and ownership/education disclosures. Face on camera. | Recording exists. Title, YouTube URL and measured duration pending. | Index from actual recording. `transcript-video-1.txt` link, caption status and logged-out check pending. |
| 2 | Technical overview, ≤10:00. Open with both disclosures. Face on camera. | Actual title, YouTube URL and measured duration pending. | Index architecture, evidence, AI safeguards and validation at actual timestamps. `transcript-video-2.txt` link, caption status and logged-out check pending. |
| 3 | Committee presentation, ≤8:00. Open with the live app and both disclosures. Face on camera. | Actual title, YouTube URL and measured duration pending. | Index live launch, decision rationale, limitations, reversal conditions and committee request at actual timestamps. `transcript-video-3.txt` link, caption status and logged-out check pending. |

Use YouTube Unlisted or Public with transcripts enabled. Attach transcripts or link them from the repository. Compare them against the actual audio, then correct consequential numbers, tickers, model labels, finance terminology, attributions and any omitted remarks. For Video 1, review the actual transcript before deciding whether any material inaccuracy needs correction. Later documentation alone does not require rerecording.

## Brightspace and frozen files

- [ ] Attach the same `decision-memo.md`, `validation-and-ai-use.md` and `launch-post.md` files as in the final repository snapshot. Submit the manifest with stable GitHub document links and YouTube video links. Do not submit video files.
- [ ] Confirm runnable source, dependency pins, environment template, documented public inputs, visible executed output, and the linked supporting material are all present at the final snapshot.
- [ ] Confirm the exact prior GitHub prediction commitment and executed result are both intact and linked. Keep Editions A/B for comparison rather than submitting them or labeling an ordinary development checkpoint an edition.
- [ ] Verify links, access, filenames, page and duration limits, caption accuracy and financial agreement across the Markdown, application outputs and recordings. Confirm restricted data, local exports and credentials are absent. Save the successful Brightspace receipt.

## Decision-ready evidence crosswalk

This crosswalk follows the Brightspace Capstone Analytic Rubric, assignment and student checklist. The Project 2 feedback quotes the syllabus requirement to compare two independent AI system outputs and record only exposed model identifiers. The original FIN 439 syllabus still needs direct confirmation for any additional submission rules.

| Rubric category | Evidence addressing the top performance descriptor | Remaining evidence or judgment |
|---|---|---|
| Problem definition and decision usefulness · 60 | The memo defines the intended committee, horizon, action, constraints, reversal conditions and separate system-use request. The frozen replay and interface audit demonstrate that a company valuation materially changes funded portfolio stress. Edition A/B are retained and not submitted. | Review proposed personal mandate rationale and intended use. |
| Data integrity and traceability · 60 | The source ledger gives provenance, as-of times, units, transformations, exclusions and redistribution boundaries. SEC facts reconcile to the engine. Optional later-vintage market data are outside the decision path. | Confirm the final public snapshot and independent access. |
| Financial soundness and judgment · 80 | The source ledger, decision memo and executed reversal analysis reconcile conventions, bridges, constraints and benchmarks. They separate the 15% price/value screen from the funded stress constraint and describe risks and reversal triggers. | Confirm proposed economic rationales. Annual loss tolerance, suitability and execution evidence remain unresolved. |
| Technical execution and usability · 60 | Pinned dependencies, credential-free commands, executable model and visible output are present at the freeze. Interface audit and validation cover input rejection, provider failure and safe case preservation. | Obtain independent README-only reproduction from the final snapshot. |
| Validation, sensitivity and reproducibility · 100 | Known answers, controlled sensitivity and contradiction tests, complete AI-off prediction and subsequent result, live and mocked results, and the genuine independent Purdue correction address the highest-risk claims. Limitations drive the supervised-use recommendation. | Complete the classmate run and approve the independent-system comparison. |
| Professional communication · 40 | The four narratives use consistent disclosures, scope and committee decisions. This manifest defines audience-specific video and transcript checks. | Finish recorded materials, verify two-page memo rendering, test accessibility, complete titles/durations/indices and submit the actual package. |

## Project 2 feedback closure checks

| Feedback themes | Evidence and status |
|---|---|
| Fictional case attribution, rationale, annual loss limit; classroom-input provenance and favorable sensitivity | The memo and source ledger give case ownership and proposed rationale. The 7% objective is illustrative. Annual suitability remains open. The executed locked test and reverse DCF show favorable sensitivity and its limit. Personal approval pending. |
| Missing ETF and macro rows, reproducibility and broken links | The January case uses committed source and assumptions and requires no licensed ETF or macro input. The optional later research has separate access restrictions. Final remote cold run pending. |
| Third-person ownership and conflicting output bases | Current narratives distinguish my work from automated checks and Codex execution. Dated reports preserve their original context. The inherited classroom return, illustrative objective and funded instantaneous stress are separate. Recorded speech pending review. |
| Missing model/date/disposition, second independent output and cold run | Interaction ledger and comparison draft capture available evidence and explicit gaps. Retrieve earlier metadata where possible, complete the Claude record and my assessment, and obtain reviewer evidence. |
| Missing attachments and incomplete/outdated manifest, snapshot and transcripts | This working manifest supplies the required fields. Supply actual titles, durations, indices and checked transcripts from recordings, verify logged-out access, confirm the final snapshot and submit matching attachments. |
