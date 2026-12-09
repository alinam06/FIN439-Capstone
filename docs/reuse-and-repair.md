# Reuse and repair

Source versions were checked against local Git HEADs and copied by commit at the starting checkpoint.

| Original | Capstone | Treatment |
|---|---|---|
| Project 1 `model.py` at `28ddb59` | `src/valuation.py` | Preserved `validate`, `forecast`, `check_statements`, `discount_cashflows`, `value`, `base_reconciliation`, and `run_checks`. Removed embedded report generation. Added explicit operating-cash exclusion to the equity bridge and finite reconciliation guards. |
| Project 2 `src/assumptions.py` and `src/portfolio.py` at `7c8cbb7` | `src/assumptions.py`, `src/portfolio.py` | Preserved classroom return and risk inputs and solver. Extracted existing weight validation for reuse. Only the classroom reference is passed into annual metrics. The fictional fifth sleeve remains in legacy tests and carries zero benchmark weight. |
| Project 2 `src/judgment.py::transition` and `src/committee.py::recommendation` | `src/integration.py::evaluate_overlay` | Reused the gross traded dollar fee convention and distinction between feasibility and clearance. Adapted trade math to fund fees with the equity sale and replaced the ETF/classroom policy with a separate issuer, portfolio and evidence screen. These functions were used as design references and are not direct imports. |

The initial local Git checkpoint `8796157` contains the original calculation sources and the in-memory baseline results. See [assumptions](../data/sources-and-assumptions.md) and [Stage 2 validation](../outputs/stage2-validation.md).

## Stage 3

`src/integration.py` now accepts the Stage 3 demonstration policy while retaining the original Stage 2 policy and CLI reproduction switch. The core FCFF and portfolio math are unchanged. The proposal/approval path permits one bounded adjustment to the structural impairment assumptions, using the original forecast and portfolio functions. `src/ai_review.py` adds new evidence selection, qualitative review, response validation, and disposition. `src/review_view.py` keeps the workflow local and exports records. The original project repositories remain outside this build.

The professor-demo follow-up hardened the existing Purdue client and exposed reconsideration conditions from the existing calculations. It introduced no financial formula or forecast changes. The financial-case snapshot reuses the existing versioned evidence packet and leaves the review log separate.

Stage 3B kept the original finance engines and the authenticated Purdue urllib path. It added a private launcher and optional research-data adapters with a read-only app panel. After installing Python certificates, I verified live Purdue connectivity and an Alpha Vantage symbol lookup. I later retrieved Alpha Vantage monthly adjusted history and exact-accession SEC facts in my Mac Terminal. Automated adapter tests use fixtures. [Executed retrieval and reconciliation](../outputs/stage3-validation.md) The January snapshot remains the reproducible appraisal and portfolio input.
