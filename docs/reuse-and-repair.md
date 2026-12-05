# Reuse and repair

Source versions were checked against local Git HEADs and copied by commit at the starting checkpoint.

| Original | Capstone | Treatment |
|---|---|---|
| Project 1 `model.py` at `28ddb59` | `src/valuation.py` | Preserved `validate`, `forecast`, `check_statements`, `discount_cashflows`, `value`, `base_reconciliation`, and `run_checks`. Removed embedded report generation. Added explicit operating-cash exclusion to the equity bridge and finite reconciliation guards. |
| Project 2 `src/assumptions.py` and `src/portfolio.py` at `7c8cbb7` | `src/assumptions.py`, `src/portfolio.py` | Preserved classroom return and risk inputs and solver. Extracted existing weight validation for reuse. Only the classroom reference is passed into annual metrics. The fictional fifth sleeve remains in legacy tests and carries zero benchmark weight. |
| Project 2 `src/judgment.py::transition` and `src/committee.py::recommendation` | `src/integration.py::evaluate_overlay` | Reused the gross traded dollar fee convention and distinction between feasibility and clearance. Adapted trade math to fund fees with the equity sale and replaced the ETF/classroom policy with a separate issuer, portfolio and evidence screen. These functions were used as design references and are not direct imports. |

The initial local Git checkpoint `8796157` contains the original calculation sources and the in-memory baseline results. See [assumptions](../data/sources-and-assumptions.md) and [Stage 2 validation](../outputs/stage2-validation.md).
