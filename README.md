# BoilerPortfolio — AI Investment Intelligence

**AI use.** I used ChatGPT for project planning, financial explanations, prompt development, and writing assistance. Codex assisted with implementation, debugging, testing, and documentation. Claude evaluated the application, recommended validation improvements, and provided a separate Netflix valuation challenge. Purdue GenAI Studio supplied integrated financial research and valuation challenges using `gpt-oss:120b`.

**Ownership and purpose.** I am responsible for the financial judgments and recommendations. BoilerPortfolio is an educational project and does not constitute investment advice.

[Capstone submission manifest](manifest.md)

## Overview

An attractive company valuation does not by itself settle a portfolio decision. The funding trade, transaction costs, and added downside can change whether the position fits the mandate. BoilerPortfolio connects a standalone discounted cash flow valuation to a funded portfolio stress test so analysts, portfolio managers, and investment committees can assess both questions together.

Netflix is the implemented company case. The January 23, 2026 post-filing retrospective uses an illustrative five-year, $5 million portfolio starting at 60% global equity and 40% investment-grade bonds. The $86.12 regular-session close predates the filing cutoff and serves as the historical benchmark price. Later market research stays separate. [Sources and assumptions](data/sources-and-assumptions.md)

## Explore the application

[Open BoilerPortfolio on Streamlit](https://boilerportfolio-capstone.streamlit.app/)

The public version is designed to run the frozen January analysis without credentials. Live Purdue research requires authorized Purdue access. Later market research uses private local snapshots, which require authorized provider access to retrieve or refresh.

## Presentation videos

| Video | YouTube | Duration | Transcript |
|---|---|---:|---|
| Video 1 — AI Development and Research Evolution | [Watch video](https://youtu.be/ej2YSz1O3Rc) | 7:12 | [Transcript](docs/transcript-video-1.txt) |
| Video 2 — Technical Ownership and Financial Validation | [Watch video](https://youtu.be/l78DBUGm3m8) | 7:58 | [Transcript](docs/transcript-video-2.txt) |
| Video 3 — Investment Committee Presentation | [Watch video](https://youtu.be/7lNlvzKFJoc) | 6:42 | [Transcript](docs/transcript-video-3.txt) |

All three videos are unlisted on YouTube. Video 1 exceeds the assigned six-minute limit by 1 minute and 12 seconds. Videos 2 and 3 are within their assigned limits.

Detailed timestamp indices and submission information are available in the [capstone submission manifest](manifest.md).

## January decision

| Measure | Result |
|---|---:|
| Historical reference close | $86.12 |
| Low intrinsic value per share | $40.97 |
| Base intrinsic value per share | $50.05 |
| High intrinsic value per share | $59.17 |
| Severe deterioration value per share | $14.41 |
| Implied downside relative to the close | 41.89% |
| Proposed purchase | $250,000 |
| Additional modeled stress loss | $183,613.40 |
| Additional stress-loss budget | $100,000 |
| Highest whole-cent price meeting the valuation requirement | $43.51 |
| Maximum modeled risk-compatible purchase | Approximately $136,156 |
| Authorized investment | **$0** |

**Investment.** Do not initiate the Netflix position. The base case fails the 15% upside hurdle, and the modeled incremental stress loss exceeds budget. The price threshold and position-size limit address separate tests. Reconsider only once both pass and the analyst verifies the mandate, liquidity, issuer exposure, and execution terms.

**System use.** Revise before formal approval. Permit supervised research and scenario analysis, with material inputs and AI interpretations independently checked. The completed independent cold run supports application reproducibility and usability. Formal approval still requires further AI reliability improvements, verification of unresolved financial assumptions, and committee agreement on intended use.

[Decision memo](docs/decision-memo.md) · [Executed January results](outputs/stage4-validation.md) · [Reconsideration analysis](docs/advanced-decision-validation.md)

## Workspaces

| Workspace | What you can do |
|---|---|
| Executive Overview | Review both recommendations, binding limits, and reconsideration thresholds. |
| Company Analysis | Review filing facts, forecast statements, cash bridges, and valuation sensitivities. |
| Portfolio Intelligence | Examine the mandate, funding trade, fees, and resulting allocations. |
| Market Research | Compare realized returns and risk over 36- or 60-month windows using authorized private snapshots. |
| Risk & Scenarios | Compare a hypothetical assumption change with the active case using a separate preview. |
| AI Research Copilot | Examine calculated results and challenge the underlying reasoning with source-linked Purdue research. |
| Data & Validation | Review source provenance, inspect provider status, export or restore financial cases, and access the locked-test workflow. |

### Opening a terminal

If you are unfamiliar with command-line tools:

- **macOS:** Press Command + Space, search for Terminal, and press Enter.
- **Windows:** Open the Start menu, search for PowerShell, and open the application.
- **Visual Studio Code:** Select Terminal → New Terminal from the top menu.

Enter the installation commands below one at a time, pressing Enter after each command.

## Run locally

Install Git and **CPython 3.14**. Open Terminal on macOS or Linux, or PowerShell on Windows. GitHub access and a package index are needed for initial setup. Once installed, the January analysis runs without API keys or private data.

```sh
git clone https://github.com/alinam06/FIN439-Capstone.git
cd FIN439-Capstone
```

If GitHub asks you to sign in, use an account with access to the repository. Run the following from the cloned directory.

**macOS or Linux**

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m src.integration
.venv/bin/python -m streamlit run app.py
```

**Windows PowerShell**

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m src.integration
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the **Local URL** printed by Streamlit and select **Executive Overview**. Confirm the $86.12 reference close, $50.05 base value, $183,613.40 additional stress loss, and $0 authorization. The CLI prints losses as negative profit and loss. Use `Ctrl+C` in the terminal to stop the server. For the legacy Stage 2 policy, append `--stage2` to the integration command.

### Independent cold run

On December 9, 2026, an independent classmate successfully installed, tested, and launched BoilerPortfolio on macOS using Python 3.14.4 and the README instructions.

The process took approximately four minutes. She reported that all automated tests passed, the application launched successfully, and no errors or additional assistance were required. She also confirmed that the investment decision and key financial outputs were displayed.

Based on her feedback, I added instructions for opening Terminal and PowerShell to make the setup process more accessible to first-time users.

The tester did not provide the exact commit hash, test count, or numerical financial outputs. These limitations are documented in the [independent cold-run record](docs/cold-run-record.md).

## Optional provider access

Copy [.env.example](.env.example) to a local `.env` with `cp .env.example .env` on macOS or Linux, or `Copy-Item .env.example .env` in PowerShell. If you already have a `.env`, keep it. Open the file in a text editor and fill only the settings you need. Keep credentials, provider snapshots, and raw AI exports local and Git-ignored. Existing environment variables override entries in `.env`.

| Integration | Setting and use |
|---|---|
| Purdue GenAI Studio | Set `GENAI_API_KEY` and `GENAI_MODEL=gpt-oss:120b` for an authorized account. Launch with `python -m src.local_settings`, using your virtual-environment interpreter in place of `python`. The launcher reads only the Purdue settings. Use **Advanced and audit → Provider connection** to check the authenticated model list. [Purdue API guide](https://docs.rcac.purdue.edu/services/genai/api/) |
| SEC EDGAR | Set `SEC_USER_AGENT` to your application name and contact email. The adapter verifies the pinned Netflix FY2025 accession and selected annual facts. [Provider instructions](docs/data-provider-plan.md) |
| Alpha Vantage | Set `ALPHAVANTAGE_API_KEY` for authorized monthly adjusted history. NFLX, VT, and LQD support separate historical analytics. LQD is a US investment-grade corporate bond proxy. [Provider instructions](docs/data-provider-plan.md) |

From the repository root, retrieve a dataset with `python -m src.research_data sec-nflx` or `python -m src.research_data NFLX`, again using your virtual-environment interpreter. Retrieve VT and LQD separately if needed. A cached run reuses its local snapshot. Startup makes no provider requests. Use `--refresh` deliberately to replace a snapshot and respect provider access and usage limits. Later adjusted closes are distinct from the frozen January reference quote. [Cache coverage and retrieval evidence](outputs/stage3-validation.md)

If a python.org macOS installation lacks certificates, run **Install Certificates.command** from **Applications → Python 3.14**. The optional diagnostic `python -B tools/check_api_connectivity.py --completion` makes live provider calls. If Purdue is unavailable, the deterministic results remain available. The manual research option uses the exact prompt and a genuine response. Review the filing, figures, and claim before recording your disposition. [Provider and recovery validation](docs/copilot_reliability_validation.md)

## Validation and submission evidence

I designed the fictional portfolio case to evaluate a funded Netflix investment. The mandate is illustrative, and its stress-loss budget covers additional instantaneous loss from the trade. Annual loss tolerance and portfolio suitability remain unresolved. [Source ledger and rationale](data/sources-and-assumptions.md)

[Decision memo](docs/decision-memo.md) · [Validation and AI-use record](docs/validation-and-ai-use.md) · [Independent AI comparison](docs/independent-ai-comparison.md) · [Launch post](docs/launch-post.md) · [Rubric crosswalk and remediation checklist](docs/submission-manifest.md)

The load-bearing AI component is [`src/ai_review.py::request_challenge`](src/ai_review.py#L486). Its checks cover numerical claims, sources, case version, and scenario bounds. An analyst separately checks the interpretation and approves any scenario application.

Codex ran the frozen suite, which passed **81 tests**. The mocked Copilot benchmark improved from **18/40 to 31/40**. The genuine Purdue run passed **4/15** strict checks and preserved the active case on all 15 turns. The independent AI review and the official locked test are documented separately.

- [Decision memo](docs/decision-memo.md) · [Validation and AI-use record](docs/validation-and-ai-use.md) · [Launch post](docs/launch-post.md)
- [Independent AI correction](docs/independent-ai-review.md) · [Committed prediction](docs/locked-changed-input.json) · [Executed locked result](docs/locked-changed-input-result.json)
- [Development history](docs/development-log.md) · [Project reuse](docs/reuse-and-repair.md) · [Interface audit](docs/interface-audit.md) · [Evidence graph](docs/evidence-graph.md) · [Failure budget](docs/failure-budget.md)


The official locked test is already complete. To inspect the procedure, open **Data & Validation → Locked Changed-Input Record**. The workflow locks and exports an independently written AI-off prediction. It checks the exact committed file and the GitHub branch before it allows the designated run. Review the archived results above to reproduce the evidence trail without repeating the official experiment.

- [Independent cold-run record](docs/cold-run-record.md) — Independent installation, testing, application launch, and usability feedback.
- [AI interaction ledger](docs/ai-interaction-ledger.md) — AI systems, model identifiers, material contributions, and analyst dispositions.
- [Final presentation videos and timestamp indices](manifest.md#videos-and-timestamp-indices) — Recorded development, technical validation, and committee presentations.
