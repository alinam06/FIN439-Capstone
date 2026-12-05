# BoilerPortfolio — AI Investment Intelligence

OpenAI Codex assisted with repository planning, code reuse, implementation, and validation.

The analysis and decision are the student's responsibility. This is for education and does not constitute investment advice.

## Run Stage 2

Use CPython 3.14 from this directory. The installed environment used for Stage 2 was Python 3.14.7 with the pins below. Package installation requires access to a Python package index. Both the calculation and app run without keys or market-data downloads.

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m src.integration
.venv/bin/python -m streamlit run app.py
```

On Windows use `py -3.14` to create the environment and `.venv\Scripts\python.exe` to launch. Open the local URL printed by Streamlit. The CLI prints the default inputs, valuation packet, trades, stress results and gate status as JSON.

## Use the historical case

The default view anchors the analysis to the January 23, 2026 post-filing retrospective and uses the earlier regular close as the price reference. The 60/40 portfolio is a classroom reference. Edit the provisional position, valuation threshold, constraint or cost inputs and submit the form to see the effect. Modeled eligibility and clearance appear separately. The only annual return and volatility figures are the original classroom benchmark assumptions. All overlay scenario shocks are instantaneous.

- [Executed starting evidence](outputs/stage2-baseline.md)
- [Executed Stage 2 result and validation scope](outputs/stage2-validation.md)
- [Source and assumptions ledger](data/sources-and-assumptions.md)
- [Reuse and repair record](docs/reuse-and-repair.md)
- [Evidence graph](docs/evidence-graph.md) and [interface audit](docs/interface-audit.md)

The install sequence needs independent cold-run verification. GenAI Studio integration and the student's locked experiment are pending.
