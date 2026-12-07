# Development log

## 2026-12-05 — Starting checkpoint

BoilerPortfolio — AI Investment Intelligence supports an institutional committee considering a funded NFLX allocation within a diversified portfolio. The proposed product includes company research, portfolio and scenario analysis, evidence, and contextual AI review.

- Project 1 at `28ddb59ccd2ba0683a3d8ae981930ebeac22c950` provides an offline FCFF model, statement bridges, scenarios, and known-answer checks.
- Project 2 at `7c8cbb7c4c82659abcbe136c8edf6bbc0d259729` provides classroom portfolio metrics and constraints, historical ETF risk, trade-cost arithmetic, and committee dispositions.
- Baseline issues include Project 1's filing/price time mismatch and all-cash bridge, and Project 2's assumed classroom inputs, restricted ETF history, and complex navigation. The baseline results and selected source files are frozen here before financial repairs.
- Plan: pass a verified historical valuation packet into a funded NFLX overlay on a credential-free 60/40 reference. Show pre/post stress, funding displacement, trading costs, eligibility and unresolved mandate gates. Retain annual-risk calculations for the original classroom benchmark only.
- Open items: student approval of mandate and threshold, share treatment, implementation evidence, public cold run, and Purdue AI access. Final recommendations are outside this checkpoint.

The assignment and handout say Editions A and B are retained for comparison and neither is submitted. The materials reviewed do not specify how a new local technical checkpoint must be designated as an edition. This commit is a development baseline, with formal edition designation unresolved. The separate capstone Locked Changed-Input Record requires the student's AI-off prediction committed to GitHub before running the designated experiment.

## 2026-12-05 — Stage 2 integration

- Baseline commit `8796157` preserves the starting calculations and actual known answers.
- Verified the historical market reference and split basis, the 10-K acceptance time, and both components of the diluted proxy. Adopted a provisional operating-cash exclusion while preserving the original bridge for comparison.
- The dated packet now feeds the valuation headroom gate and stress calculations. The portfolio checks can independently block an overlay and unresolved implementation evidence keeps clearance at zero.
- Six tests passed, and a Streamlit application-script check exercised the default case and a rejected unfundable trade. See the visible output for exact scope.
- Outstanding: analyst approvals, independent README-only cold run, fresh locked experiment after the student's committed prediction, and the AI challenge and disposition. No claims of completed studio milestones or formal Edition A/B designation.

## 2026-12-05 — Stage 3 guarded research prototype

Started from clean local Stage 2 commit `53c69cb` and reproduced six existing tests before editing. Reread the assignment, 400-point rubric, checklist, handout and both studio guides. The prior technical checkpoints remain available without a new formal Edition designation.

BoilerPortfolio now presents one buy-side workflow. Netflix supplies the issuer valuation and disclosures. A hypothetical funding trade shows the portfolio consequences. The committee evaluates the investment and the suitability of the decision-support system separately. The proposed return hurdle, liquidity reserve and portfolio loss limit are labeled policy assumptions. The valuation and trade math are preserved. The new incremental loss budget blocks the default position in addition to the existing valuation screen.

The load-bearing entry point is `src/ai_review.py::request_challenge`. It sends a versioned public packet to Purdue GenAI Studio. Three tasks interpret disclosures, locate a contradiction or missing evidence, or translate a concern into a bounded scenario. Structural guards and human verification precede disposition. Only a separately approved scenario can change the active structural stress, and the new case needs fresh review. Original responses and review history are separately recorded and downloadable.

Executed validation: 18 automated tests, including six original finance tests, two mocked Purdue transport tests and two Streamlit app-script tests. The Stage 2 and Stage 3 CLIs and installed dependency check passed. Real account access, a genuine response and student challenge, an independent cold run, and the student-authored GitHub pre-run lock remain pending. Next priorities after approval are genuine review, usability and reproducibility.

### 2026-12-05 — Stage 3 professor-demo follow-up

Continued from `e8f8fb7`. Rechecked the current Purdue API reference and attempted an unauthenticated request to the official model-list endpoint. DNS resolution failed before any HTTP response in this environment. Neither a key nor a model ID was configured. Account-specific model listing and an authenticated chat completion therefore remain open.

Reused the same Purdue request path, manual review, financial engines and case hash. Added distinct timeout, outage and incomplete-response handling, plus an app-script regression that proves a failed provider call preserves an approved case and previous records. Kept the financial data path on the frozen historical fixture. Added a versioned financial-case export separate from the AI review log, with restoration and provider ingestion reserved for later. The decision view identifies the price and risk conditions for reconsideration.

Final follow-up validation passed 19 automated tests. The transport regressions remain mocked. No genuine AI result, locked experiment, cold-run claim, paid service, or final committee recommendation was added.

### 2026-12-05 — Stage 3B provider connectivity and private research integration

The student installed the python.org Python 3.14 certificates and ran the redacted diagnostic in their regular Mac Terminal. Their report confirms a populated trust store (113 CA certificates), DNS for both hosts, authenticated Purdue model-list JSON through urllib, Requests and curl, availability of `gpt-oss:120b`, and an actual authenticated completion matching the smoke-test prompt through urllib. This is transport evidence, separate from the pending Netflix financial challenge and the student's own disposition. The user also reported a successful Alpha Vantage NFLX ticker lookup through urllib. Later Requests and curl symbol lookups returned provider notices or unexpected schemas of unconfirmed cause.

Preserved urllib and TLS checks. Added a local copilot launcher, documented the macOS trust fix, and integrated optional private Alpha Vantage monthly snapshots and exact-accession SEC Company Facts research. Snapshots are local, separate from the historical decision and copilot packet, and reused without provider calls. No valuation or portfolio math changed. All 25 automated tests passed, including synthetic provider, private cache, source boundary, and offline app checks. Authenticated monthly prices and the end-to-end live SEC adapter remain unverified. No Stage 4 work, locked experiment, or final recommendations were undertaken.

### 2026-12-05 — Stage 3B live data receipt and audit

The student successfully retrieved NFLX, VT and LQD monthly snapshots and four annual USD facts from the exact Netflix SEC filing in their regular Mac Terminal. The local audit inspected all four private caches without new requests. It confirmed 294 NFLX, 221 VT and 292 LQD completed months, 221 common matching price dates, no duplicate or missing months within any series, and exact USD-million reconciliation of the four SEC figures to the frozen engine. Retrospective price adjustments, corporate-action spot checks and calendar validation are recorded in the validation evidence. The previously verified Purdue completion remains a transport smoke test.

The optional panel is the only current app consumer of the live snapshots. Valuation, annual classroom benchmark assumptions, funded downside and the Purdue evidence packet are unchanged. The Stage 4 plan defines a separately versioned historical research case, statistical conventions, approval and refresh gates, and credential-free review. No historical decision replay, redesign, final recommendation or student-locked run was executed.

### 2026-12-05 — Stage 4 shared workspace and historical analytics

Built a separate monthly historical research engine and smoke-checked it on the three private snapshots. The 36/60-return windows use 37/61 aligned prices. Added realized risk, adjusted-price paths, drawdowns and an annual-rebalance funded proxy with explicit fees. The January DCF and decision remain reproducible without provider inputs.

Replaced the single-page prototype with seven sidebar sections around one deterministic case. Added editable operating-case assumptions and portfolio funding, held versus active scenarios, and schema-validated restoration that recalculates from inputs. Reused the Purdue review and approval workflow, with case hashing covering the edited financial inputs. The read-only provider panel now supports deliberate refresh; failure retains the previous snapshot. Existing user-verified provider evidence remains intact.

All 34 automated tests passed, retaining 25 original test cases and updating app-script selectors for the navigation. AppTest exercised all seven pages with the real cache. A browser visual check was blocked by macOS Computer Use permissions and the sandbox's refusal to bind a new local server. No live provider request, analyst disposition, official locked experiment or submission material was produced during Stage 4.

### 2026-12-05 — Stage 4 dark-terminal design acceptance pass

Applied the approved palette through native Streamlit dark theme settings and CSS scoped to the app's keyed sidebar and analytical card containers. Matched the Vega-Lite chart axes, grids, annotations, series and surfaces to the palette. Retained the shared January case, later-vintage charts, provider controls and review guardrails.

Re-ran the 34 tests and all seven application pages, including both real-data return windows. Inspected chart specifications and contrast between primary text and main canvas, secondary text and cards, and the active navigation accent and sidebar. Browser visual acceptance remains open because the earlier macOS access and sandbox socket restrictions prevented visual QA. Added a laptop-width acceptance walkthrough to the README.

### 2026-12-05 — Stage 4B committee briefing and Purdue research conversations

Replaced implicit allocation stacking with exact segment bounds and independent portfolio rows. Executive Overview now shows actual-versus-required gates, a structural loss comparison, a directly computed price hurdle, reported facts and provider status. Market Research now leads with realized performance and overlay deltas, and Company Analysis reports FY2023–25 comparative trends from the FY2025 filing with FY2025 cache reconciliation.

Custom and suggested research questions now pass through the existing Purdue path and structured response guards. Conversations retain independently reviewable raw replies and exact prompts, while only bounded earlier questions from the same case and thread can enter a later request. Quantitative citations resolve to approved evidence values. Insufficient evidence can be recorded without a scenario. Scenario preview uses the deterministic engine and has no effect until the analyst records acceptance, confirms verification and explicitly applies it. The established default model is gpt-oss:120b. No provider call happens on rerun.

All 41 automated tests passed. Mocked transport and app-script tests covered custom-question delivery, numeric reference guards, rate limiting, conversation archival, private data handling, offline behavior, and approval propagation. AppTest exercised all seven pages and both real historical windows. The actual case-specific Purdue research and analyst disposition remain with the student. Visual browser acceptance remains open.

### 2026-12-05 — Stage 4C targeted usability and production citation guard

Replaced the browser-sensitive allocation chart with two independently laid out HTML tracks, each with exact weights below. Shortened currency KPIs and labels, added the exact values to help text, made the risk-budget excess explicit, and used calculated historical metrics to describe the overlay's realized trade-off. The provider summary retains retrieval status and a compact timestamp.

Inspected the student's genuine Purdue export. The model placed approved metric `structural_pnl` alongside source `NETFLIX-CONTENT` in `evidence_ids`. The older prompt relied on the embedded packet and generic field examples to communicate the allowed namespaces. Broadened the prompt's explicit guidance, with source and metric allowlists and an example. A local, analyst-initiated citation correction moves only exact known metric IDs and reruns the entire guard. The genuine original export is preserved in private validation. No provider retry or approval was performed.

All 47 tests passed, all seven pages rendered in AppTest, and the financial baseline is unchanged. Actual browser access remained unavailable, so the README includes a laptop-width and browser zoom checklist.

### 2026-12-05 — Stage 4D chat-first usability refinement

Continued from `92397d8`. Rephrased decision labels and limit explanations in plain language while retaining calculation definitions in tooltips and methodology. Replaced the primary research form with one native chat input, actionable question shortcuts and chronological turns. A deterministic rule routes scenario requests, evidence gaps and other research. Advanced controls offer a manual override and show the exact prompts, raw replies, source packets, provider tools, archives, manual entry and audit exports. Supporting sources and analyst review stay with each answer.

The same Purdue request, citation repair, stale-case checks, approval guard and finance engines remain in use. Automated testing covered the updated chat submission and follow-up paths with mocked provider transport, offline short cuts, and the archived genuine Stage 4C response remains private. All 49 tests passed. No live research or Locked Changed-Input run was performed during Stage 4D. Browser visual checks remain pending.

### 2026-12-05 — Stage 4E product audit and read-only research tools

Recorded the existing capability, provider evidence, and usability gaps before implementation. Kept the existing Streamlit and Python architecture. Connected the decision briefing to research, revised the prompt for a direct answer, and introduced a one-tool protocol through the verified Purdue text API. The allowlist is restricted to reported facts, valuation, investment requirements and a bounded structural stress preview. An immutable preview and matched analyst approval remain distinct.

All 57 tests passed. Replaying the actual archived Stage 4C answer identified a substantive contradiction beyond its citation formatting. It described a current buy recommendation despite zero cleared weight. The guard now blocks that claim, even after source-reference correction. Live quality questions are documented for the student's independent check. No new live research prompt, analyst review, Locked Changed-Input experiment or decision case mutation was performed.

### 2026-12-05 — Product quality review and end-of-day checkpoint

Reviewed the student's four reported live Purdue outcomes. Decision and portfolio replies omitted material figures, a profitability reply suggested calculating ratios instead of providing them, and a plain-language follow-up failed validation. The student remains dissatisfied with the dashboard's cohesion and the Copilot's financial usefulness.

The code audit found optional tool execution and quantitative references for ordinary questions, a common research-report schema, and follow-up context containing prior questions without their validated answers. These are verified code findings. The available private export documented a different turn, so the exact routes and validation outcome for the four reported turns remain unverified. All 57 automated tests passed during the audit at `b6623f4`.

Proposed Python-first financial results, inline source-linked figures, shorter evidence-bound Purdue interpretations, and case-safe follow-ups. This remains an architecture proposal pending student approval. This checkpoint records the review only. Local data and research records were retained. The official Locked Changed-Input exercise and independent analyst validation remain pending.

### 2026-12-07 — Calculation-first research and decision workspace

Read the Brightspace 400-point rubric, original assignment summary and course handouts before implementing. Preserved `afcd8ab` on the local pre-edit checkpoint branch. Grouped metrics, reduced heading and navigation density, led with the decision and risk before secondary controls, and made reported performance the first company tab.

Python now calculates the valuation, decision, profitability and stress figures before ordinary Copilot answers. The guarded interpretation is optional for viewing the figures. Follow-ups in the same case can reuse the previous result and validated answer. Updated market research stays out of January prompts and sending its aggregates to Purdue requires explicit permission. The stricter assumption challenge and scenario approval path remain available. Added filing-based cash-flow, capex and cash/debt comparatives without changing model inputs.

All 60 tests passed. All seven pages rendered in AppTest with and without caches. The CLI reconciled the January baseline. One authenticated Purdue request attempt failed to connect, and sandbox and Chrome permissions blocked visual testing. The test method and local steps are in [December 7 validation](december-7-validation.md). No locked experiment or independent student review was executed.

### 2026-12-07 — Authenticated model selection and benchmark

Verified Purdue's documented GET model catalog and per-user 20-request limit. Added a session-only selector populated from the authenticated catalog. Record the reported model for direct and challenge completions, including the initial model in a tool trace. Added a private three-model comparison with five fixed January prompts per candidate, original responses, timing, guard outcomes, and a manual financial-quality rubric. The request schedule uses at most 16 calls per completed run. No model ID was inferred from its public display name.

The authenticated catalog request failed to connect from this environment. No model completions were attempted, and there is no live ranking or default change. All 63 tests passed, including mocked catalog and selection checks and the fixed-input benchmark test. The existing key, financial models and official Locked Changed-Input Record were untouched.

### 2026-12-07 — Product presentation reconstruction

Saved the pre-edit checkpoint at `39862ec`. Replaced the presentation shell, built shared financial panels and figure strips, and reorganized the Executive Overview around decision, valuation, and stress headroom. Rebuilt the company and portfolio workflows around filed results and funding consequences. Market Research, Scenarios and Data & Validation use the shared panels, and the Copilot shows concise calculations with expandable supporting evidence and suppresses duplicate displays on same-result follow-ups.

All 63 tests passed and the seven-page AppTest smoke ran with and without local datasets. The frozen figures reconciled. Browser capture and visual acceptance are pending because the local server bind and Chrome access were unavailable. The reconstruction does not claim a new live provider result or student validation. See [presentation validation](presentation-validation.md).

### 2026-12-07 — Advanced investment decision and validation tools

Read the capstone requirements and Brightspace rubric, then saved the pre-change checkpoint at `fc15c1a`. Added an engine-backed valuation reversal and funded position limit, an isolated scenario laboratory, and a student-authored prediction record that checks exact GitHub commitment before executing. Added semantic numerical claim checks and a two-sided filing-based AI challenge. The existing monitor adapters were audited and no new quote or filing endpoint was enabled.

The January valuation, funded stress result and zero live authorization reconcile. All 73 tests passed, including synthetic locked-record tests. The real Locked Changed-Input Record, genuine review and live GitHub proof remain for the student. See [advanced decision validation](advanced-decision-validation.md).
