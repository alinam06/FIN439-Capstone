# Stage 2 executed results

Executed Dec. 5, 2026 on local CPython 3.14.7, NumPy 2.5.5 and Streamlit 1.67.0.
This is a post-filing retrospective at 16:06:33 ET with the earlier 16:00 ET reference close.

## Valuation

| Scenario | Original all-cash USD/share | Excluding $5,000m operating cash USD/share |
|---|---:|---:|
| low | 42.13 | 40.97 |
| base | 51.20 | 50.05 |
| high | 60.33 | 59.17 |
| structural_impairment | 15.57 | 14.41 |

The bridge reduces each value by about $1.16 per share and leaves EV unchanged.
The $86.12 reference close gives -41.89% base valuation headroom.

## Funded comparison

The legacy classroom 60/40 reference implies 6.65% annual net return and 10.46% annual volatility.
Global equity sold $250,500.50, NFLX bought $250,000.00, and trade costs total $500.50.
The resulting post-cost weights are 54.9955%, 40.0040%, 5.0005% for global equity, IG bonds and direct NFLX, respectively.

| Scenario | NFLX instantaneous repricing | Reference P&L USD | Proposed P&L USD | Incremental P&L USD |
|---|---:|---:|---:|---:|
| low | -52.43% | -300,000.00 | -406,518.12 | -106,518.12 |
| base | -41.89% | -300,000.00 | -380,172.85 | -80,172.85 |
| high | -31.29% | -300,000.00 | -353,677.61 | -53,677.61 |
| structural_impairment | -83.27% | -300,000.00 | -483,613.40 | -183,613.40 |

The provisional valuation threshold blocks the modeled position. The default candidate does not breach the three numerical portfolio limits. Unresolved evidence leaves cleared weight at 0%.

## Executed validation

- Six unit tests passed with `python3 -B -m unittest discover -s tests -v`.
- The reused Project 1 checks returned 11 passes within the known-answer unit test. The Project 2 classroom calculations reproduced the 7.11% ceiling and benchmark metrics.
- Streamlit AppTest reached the default result and confirmed an unfundable trade reports an error without showing old clearance.
- The installed environment passed `python3 -m pip check`. The JSON CLI executed successfully.
- Fresh environment install, independent README-only cold run, visual browser review, capstone Locked Changed-Input experiment, and GenAI challenge are pending.
