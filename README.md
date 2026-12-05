# BoilerPortfolio — AI Investment Intelligence

OpenAI Codex assisted with repository planning, implementation, and testing. The research copilot is configured for Purdue GenAI Studio once the analyst supplies local credentials.

The analysis and decisions are the student's responsibility. This project is for education and does not constitute investment advice.

BoilerPortfolio connects fundamental valuation and portfolio construction for buy-side analysts, portfolio managers, and investment committees. Netflix is the implemented historical company case. The $5 million portfolio is an illustrative mandate. The application presents separate investment and system-use decisions.

## Run locally

Use CPython 3.14 from the repository root. A package index is needed for installation. The financial case runs offline afterward.

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m src.integration
.venv/bin/python -m streamlit run app.py
```

On Windows, create the environment with `py -3.14` and replace `.venv/bin/python` with `.venv\Scripts\python.exe`. Open Streamlit's printed local URL. The finance CLI prints Stage 3 by default. Add `--stage2` to reproduce the prior policy and its gate output.

## Connect Purdue GenAI Studio

1. Sign into [Purdue GenAI Studio](https://genai.rcac.purdue.edu/) using your Purdue account. Open your avatar menu, go to **Settings → Account → API Keys**, and create and copy a key. Keep it on your computer.
2. In a private terminal, set the key for the terminal session that will launch Streamlit. On macOS or another shell with Zsh, enter the following and paste your key at the hidden terminal prompt.

   ```sh
   read -rs 'GENAI_API_KEY?Purdue API key: '
   export GENAI_API_KEY
   ```

   In PowerShell 7, use `$env:GENAI_API_KEY = Read-Host "Purdue API key" -MaskInput`. In Windows PowerShell 5, use `$env:GENAI_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host "Purdue API key" -AsSecureString)).Password`.
3. Start Streamlit from that terminal and click **Check Purdue connection and list model IDs** under **AI Research Copilot**. This calls the account model list, so no model ID is needed yet. Copy an available ID exactly. The model names in service documentation are examples. Availability depends on the account.
4. Stop Streamlit with Ctrl+C, set `GENAI_MODEL` using the actual returned ID, and restart from the same terminal.

   ```sh
   export GENAI_MODEL='REPLACE_WITH_ACCOUNT_MODEL_ID'
   .venv/bin/python -m streamlit run app.py
   ```

   In PowerShell use `$env:GENAI_MODEL = 'REPLACE_WITH_ACCOUNT_MODEL_ID'`. The application reads environment variables. The public `.env.example` lists the names and contains no values.
5. Choose **Find missing evidence or a contradiction**, preview the packet, and click **Request Purdue research**. A model list confirms account authentication. A returned completion confirms the chat route. Guard success and your independent source review are separate checks.

**Troubleshooting.** A disabled request button indicates missing key or model settings. For denied access, check your Purdue account, key and model access. If a model request is rejected, recheck the account's exact model ID. For a timeout, check your connection or use the manual route. If rate limited, wait before retrying. See the [Purdue API guide](https://docs.rcac.purdue.edu/services/genai/api/). A credential-free model-list probe in the development environment failed during DNS resolution. Authenticated model listing and chat completion still require verification from your Purdue-connected session.

## Review a genuine AI finding

1. Choose **Challenge assumptions**, **Find missing evidence or a contradiction**, or **Propose a financial scenario**. The prompt includes the active historical packet, source excerpts and limits.
2. If API access fails, download the exact prompt and evidence packet. The prompt already embeds the evidence. Run it in Purdue's web interface or an actual generative AI service, then paste the genuine unedited response into **Manual fallback**. Enter the exposed provider and model and confirm provenance. The app timestamps the receipt and uses the same validator as the API route.
3. Check the original response, guard result, disclosures and deterministic financial data. Record **Accepted**, **Corrected**, **Rejected**, or **Unresolved**, with the specific independent check and reasoning. Keep a genuine challenged or corrected finding for the course evidence. Source IDs alone cannot establish factual accuracy.
4. For a scenario, verify and accept the exact proposed change, then click **Approve and run this scenario**. For a correction to the proposed adjustment itself, record the correction and request a fresh scenario. The comparison changes only the structural case and uses the existing financial engines. An applied scenario has its own case version and needs fresh AI review. Change a financial input or return to the base case to discard the active comparison.
5. Download the private review log before closing the session. It preserves the prompt, original output, evidence, route, model, UTC receipt and review times, guard results, dispositions, and approved scenario execution. Inspect the log before sharing. Save private exports under the ignored `private/` directory if storing them in this repository.

The manifest entry for the load-bearing AI call is `src/ai_review.py::request_challenge`. Its qualitative task is to link company disclosures to an independently testable weakness in the valuation or portfolio case. The system-use review stays pending when AI evidence is absent, stale or unresolved. The committee retains both decisions and live authorization remains zero.

## Export a research case

Use **Download financial case snapshot** to save the active historical inputs, mandate, source/model versions, and calculated outputs as versioned JSON. This is separate from the private AI review log. The schema provides a starting point for saved-case storage and restoration in Stage 4. Stage 3 keeps the working case in the session and offers explicit export.

Purdue GenAI Studio provides qualitative AI review. Financial data come from the frozen, source-tagged January evidence. A Purdue connection failure leaves the active financial case, any approved comparison, and prior review records available.

## Evidence and pending checks

- [Stage 3 executed output](outputs/stage3-validation.md), [Stage 2 original evidence](outputs/stage2-validation.md), and [starting evidence](outputs/stage2-baseline.md).
- [Source and assumptions ledger](data/sources-and-assumptions.md), [data-provider plan](docs/data-provider-plan.md), and [development history](docs/development-log.md).
- [Evidence graph](docs/evidence-graph.md), [interface audit](docs/interface-audit.md), and [failure budget](docs/failure-budget.md).

A real AI response and student challenge, independent README-only cold run, and the separate student-locked experiment remain pending.
