# Stage 3 executed validation — December 5, 2026

Environment: CPython 3.14.7, Streamlit 1.67.0 and NumPy 2.5.5 in the installed workspace environment.

## January historical baseline

The Stage 3 CLI reproduced the $86.12 reference close and $50.05 base value using the proposed $5 billion operating-cash exclusion. The original bridge is $51.20. The two independent portfolio and valuation screens block the proposed position. Base headroom was −41.89% against +15%. Structural impairment under the selected cash bridge was $14.41 per share. Reference structural stress P&L was −$300,000, and funded overlay stress P&L was −$483,613.40. Incremental loss of $183,613.40 is 3.67% of initial NAV, above the demonstration's $100,000 limit. The Stage 2 CLI with the prior policy reproduced the same continuous financial results and did not impose the new incremental limit. The app reports zero live authorization.

## Executed controls

- Started from clean Stage 2 and reran its six finance tests.
- Final suite: 18 tests passed via `python3 -B -m unittest discover -s tests -v`. Two Purdue transport tests mocked the HTTP provider. The synthetic manual response and acceptance in AppTest were fixture inputs only.
- The application-script tests exercised offline use, rejection of an unfundable trade, manual intake, human disposition, explicit scenario approval, changed-case review gating and stale state after input changes.
- The existing finance checks, Stage 2 and Stage 3 JSON CLI runs, and `python3 -m pip check` passed.
- No live Purdue request or genuine manual AI response was obtained. Student source review, independent browser cold run, and the designated student-locked experiment remain pending.

## Professor-demo follow-up

The December 5 follow-up suite passed **19 automated tests**. New mocked cases covered request timeouts, interrupted reads, malformed provider envelopes, and truncated completions. The Streamlit script regression injected a provider timeout after a synthetic approved scenario and verified that the scenario, prior research records, and result panel were preserved. The Stage 3 CLI still returned incremental structural P&L of −$183,613.40 and zero cleared weight.

A credential-free request to the documented Purdue model-list endpoint failed at DNS in this environment. No authentication or chat completion was verified. The Purdue account model list and genuine analyst-reviewed AI evidence remain pending.

## Stage 3B user-observed authenticated smoke test

The student ran `tools/check_api_connectivity.py --completion` in their regular Mac Terminal after installing the python.org certificates. They reported Python 3.14.7, OpenSSL 3.5.7, a discovered default CA file, 113 trusted CA certificates, and DNS resolution for both providers.

| Test | Student-reported result | Scope |
|---|---|---|
| Purdue model list | HTTP 200 JSON via urllib, Requests and curl. Configured model `gpt-oss:120b` listed. | Authenticated account access verified in the student Terminal |
| Purdue minimal prompt | urllib HTTP 200 JSON. Completion received and expected smoke-test reply matched. | Genuine completion. The raw response and a case-specific financial finding are not part of this record. |
| Alpha Vantage symbol lookup | urllib HTTP 200 JSON, lookup accepted, NFLX matched. | Verified one ticker search. Monthly history entitlement and retrieval remain unknown. |
| Later Alpha Vantage symbol lookups | Requests and curl yielded provider notices or unexpected schemas. | Cause unconfirmed. No rate-limit diagnosis inferred. |

These live tests were reported by the student, distinct from assistant-run deterministic and mocked checks. Stage 3B ran **25 automated tests** successfully. New tests use synthetic data to check monthly date and price basis, exact SEC accession and annual USD facts, no repeated cache request, failed refresh preservation, redacted errors, and app separation from optional provider data. The original financial tests and results still pass. The real financial AI challenge, student disposition, historical-price test, live SEC adapter, independent cold run and Locked Changed-Input experiment remain pending.

## Student-executed live retrieval and local cache audit — December 5, 2026

The student ran the data retrieval commands in their regular Mac Terminal after the connectivity smoke test. I inspected the resulting private files locally, without additional provider calls. This differs from synthetic automated regression evidence.

| Source | Locally verified cache | Retrieval UTC |
|---|---|---|
| Alpha Vantage NFLX | 294 completed months, June 28, 2002 through November 30, 2026 | 2026-12-05 20:22:48 |
| Alpha Vantage VT | 221 completed months, July 31, 2008 through November 30, 2026 | 2026-12-05 20:23:33 |
| Alpha Vantage LQD | 292 completed months, August 30, 2002 through November 30, 2026 | 2026-12-05 20:23:39 |
| SEC EDGAR | Exact Netflix FY2025 10-K accession `0001065280-26-000034`, four normalized USD facts | 2026-12-05 20:24:50 |

Each price series passed the local cache checks for distinct raw and adjusted price fields, finite positive closes and nonnegative distributions. A separate month check found no duplicate months, missing months between each symbol's first and last row, or weekend observations. There are **221 common months with matching observation dates** across all three instruments. The most recent 36-return window would use November 30, 2023 through November 30, 2026. The 60-return window would use November 30, 2021 through November 30, 2026. There are 210 matching price months ending December 31, 2025 if truncated to the last closed month before the January decision. This is a coverage check on a December 2026 vintage.

NFLX adjusted-to-raw close ratios show three large steps, in February 2004, July 2015 and November 2025. Verify the first two against contemporaneous corporate-action notices before using the long-run series. The FY2025 10-K documents the November 2025 ten-for-one split. The VT series has two unchanged successive adjusted-close observations. Review those source prints before classifying them as stale. The cache retains separately reported ETF distributions. An adjusted-close return should not add them again. Exchange-calendar last-trading-session checks and independent provider price verification remain open.

The SEC cache matched the filing's January 23, 2026 **21:06:33 UTC** acceptance instant. All four facts matched the frozen DCF inputs after conversion from USD to USD millions.

| FY2025 fact and SEC tag | Reported USD | Observation period | Relevance |
|---|---:|---|---|
| Revenue · `Revenues` | 45,183,036,000 | Jan. 1–Dec. 31, 2025 | Sales base for operating forecasts and margins |
| Operating income · `OperatingIncomeLoss` | 13,326,603,000 | Jan. 1–Dec. 31, 2025 | Reported EBIT before modeling adjustments |
| Cash and cash equivalents · `CashAndCashEquivalentsAtCarryingValue` | 9,033,681,000 | Dec. 31, 2025 | Enterprise-to-equity bridge starting cash. Excess cash still requires a policy judgment. |
| Operating cash flow · `NetCashProvidedByUsedInOperatingActivities` | 10,149,273,000 | Jan. 1–Dec. 31, 2025 | Historical cash conversion and reconciliation anchor for modeling cash flows |

[SEC filing detail](https://www.sec.gov/Archives/edgar/data/1065280/000106528026000034/0001065280-26-000034-index.htm) · [Netflix FY2025 10-K](https://www.sec.gov/Archives/edgar/data/1065280/000106528026000034/nflx-20251231.htm)

The earlier student-observed Purdue authenticated model list and real smoke-test completion remain transport evidence. The case-specific AI response and student disposition are still pending. Historical analytics and point-in-time validation using the later Alpha Vantage vintage are not claimed.
