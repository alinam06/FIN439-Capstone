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
