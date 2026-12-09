# Phase 1 · Copilot execution audit

Baseline `9a22cf6`. Application code, engines, source data and existing validation evidence were left untouched. These are code findings. The benchmark report distinguishes reproduced defects from risks identified by inspection.

## 1. Question

The chat normalizes whitespace, rejects invalid control characters, private credentials, emails and links, and caps length. A long or forbidden submission stops without offering supported alternate input. Short, unrelated questions pass the boundary and can receive generic financial research. [Question check](../src/ai_review.py#L149) · [Dispatch](../src/review_view.py#L117)

## 2. Context

Direct follow-ups reuse a prior answer only when recognizable wording, case version, conversation, research scope, results, and sources all match. Strict research carries three earlier questions and no validated prior answers. A preceding strict turn can leave a request for simplification without context. A market window can change while the January case hash stays the same. [Prior turn and reuse](../src/review_view.py#L126) · [Strict history](../src/review_view.py#L172)

## 3. Intent

The heuristic selects a single topic by regex precedence. Revenue growth can win over reverse valuation, portfolio can eclipse issuer cash flow, and unsupported requests fall into a generic challenge. An explicitly recognized scenario phrase still does not identify the financial operation or driver. [Workflow](../src/financial_answers.py#L23) · [Action rule](../src/review_view.py#L52)

## 4. Data retrieval

Ordinary answers use the frozen packet and selected filing comparatives. Market research depends on private aligned snapshots. The app declines updated research in the January context and deliberately withholds market data from Purdue without consent. On missing market snapshots the intended market scope is dropped and the page returns to January, making recovery a context switch. [Financial retrieval](../src/financial_answers.py#L40) · [Market aggregates](../src/workspace_views.py#L445) · [Missing market data](../app.py#L70)

## 5. Tool selection

There are four allowlisted tools and a separate set of ordinary workflows. Risk sizing and reverse valuation exist in the decision UI but are unavailable to Copilot. The valuation tool omits the separate severe value and highest qualifying whole-cent quote. Strict research may choose one model-requested tool, and any second request must be an answer. [Tool list and valuation output](https://github.com/alinam06/FIN439-Capstone/blob/9a22cf6220303662195c991a267bec070b18a90c/src/financial_tools.py#L7) · [Strict optional tool path](../src/ai_review.py#L471) · [Existing sizing and reversal](../src/decision_tools.py#L17)

## 6. Parameter construction

For scenario research the model proposes the driver, delta, and unit without a deterministic comparison to the user's wording. The strict path only supports two structural adjustments and does not normalize an explicit basis-point value or distinguish base from structural requests. A permitted but different scenario can pass. Out-of-bound values are guarded, but the reason is usually available only in the audit view. [Scenario contract](../src/integration.py#L21) · [Tool invocation](https://github.com/alinam06/FIN439-Capstone/blob/9a22cf6220303662195c991a267bec070b18a90c/src/financial_tools.py#L15) · [Final adjustment binding](../src/ai_review.py#L605)

## 7. Purdue request

The transport checks credential presence, disables redirects, limits response size and enforces a process-local rolling cap. One timeout, HTTP 429, unavailable model, or empty completion can stop interpretation without retry. The HTTP 400/404/422 group conflates malformed requests and model availability. The local cap does not coordinate other apps on the same account. [Rate and transport](../src/ai_review.py#L341) · [Completion envelope](../src/ai_review.py#L405)

## 8. Parsing

The parser requires one JSON object. A fenced valid reply, trailing comma, duplicate key or truncated output never reaches interpretation. The two-sided challenge adds mandatory citation structure when the phrase is detected. There is no repair or bounded corrective request. [Parser and required fields](../src/ai_review.py#L214) · [Direct response format](../src/financial_answers.py#L117)

## 9. Numerical verification

Typed claims use exact metric names, units, and source IDs. A wrong financial number is blocked even if it matches another metric. Digits in otherwise accurate narrative are rejected, and model-authored spelled comparisons are only partially guarded by regex. The app can display correct calculated figures without accepting the interpretation. [Direct numerical handling](../src/financial_answers.py#L117) · [Typed value and unit verification](../src/numeric_evidence.py#L46)

## 10. Financial validation

The guards reject unauthorized investment instructions, unknown sources and case mismatches. A generic or off-topic answer can still pass because structural validation does not test whether the answer resolves the user question. Independent review remains necessary. [Narrative and citation checks](../src/ai_review.py#L233) · [Readiness criteria](../src/ai_review.py#L626)

## 11. Scenario execution

Tool previews and analyst-reviewed scenarios are separate from application. A final tool interpretation must match the preview's adjustment, but that agreement does not prove it matched the user's requested scenario. Broader scenario inputs in the laboratory are not callable in Copilot. [Tool and final preview binding](../src/ai_review.py#L471) · [Approval and preview](../src/ai_review.py#L598) · [Apply control](../src/review_view.py#L512)

## 12. Presentation

Direct replies retain a calculated conclusion and financial figures when validation fails. Strict-path failures can show only a generic rejection or technical provider text. Tool-result information can be hidden in the scenario calculation expander, and the short follow-up card suppression is limited to explicitly recognized same-result follow-ups. [Turn UI](../src/review_view.py#L297) · [Direct result and fallback](../src/review_view.py#L456)

## 13. Error recovery

Direct requests preserve deterministic results on provider exceptions. A failed initial strict request produces no chat record. Failed formatting is generally unrecoverable in app, other than the narrow manual source-placement correction. Raw replies and exact prompts are available for audit. [Direct error handling](../src/financial_answers.py#L154) · [Dispatch exception](../src/review_view.py#L166) · [Citation correction](../src/ai_review.py#L527)
