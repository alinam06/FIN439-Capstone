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

## Connect Purdue GenAI Studio on macOS

1. For a python.org Python 3.14 installation missing its default trust store, run **Install Certificates.command** in Finder under **Applications → Python 3.14**, or run this once in Terminal. TLS verification stays enabled.

   ```sh
   open "/Applications/Python 3.14/Install Certificates.command"
   ```

2. Keep `GENAI_API_KEY` and the exact account model ID in `GENAI_MODEL` in the ignored local `.env` file. In GenAI Studio the key is under **Settings → Account → API Keys**. The student confirmed `gpt-oss:120b` through the authenticated account model list. [Purdue RCAC API guide](https://docs.rcac.purdue.edu/services/genai/api/) · [Python on macOS](https://docs.python.org/3.14/using/mac.html)
3. If checking a new environment, run the redacted diagnostic using the same Python as Streamlit. It makes comparison requests to both providers and can consume multiple Alpha Vantage calls. With connectivity established, use the single-symbol history check below for market data.

   ```sh
   .venv/bin/python -B tools/check_api_connectivity.py --completion
   .venv/bin/python -m src.local_settings
   ```

   The launch command reads only the two Purdue settings as plain assignments, without executing `.env`. Existing terminal values take precedence. It starts Streamlit with those settings and can start the offline app when no key is configured. On macOS without a project virtual environment, use the same `python3.14` interpreter used for the successful diagnostic, with repository dependencies installed.
4. Open the local Streamlit URL. Open **AI Research Copilot**, type a question in the chat box or use a suggested question, and review the answer and its supporting sources. An actual response to this financial prompt is distinct from the earlier one-word transport smoke test.

For a denied request, verify Purdue account and model access. For network, certificate or timeout errors, use the redacted diagnostic. The offline case and manual AI fallback remain available.

## Optional private research snapshots

The app reads existing snapshots from `private/research-data/` and never fetches them on startup. Snapshots are separate from the frozen January financial case, the AI evidence packet, and the case export.

**Alpha Vantage.** Once the account's terms permit local use, make one monthly-history request with your existing private `ALPHAVANTAGE_API_KEY`. A successful symbol lookup does not establish monthly endpoint entitlement.

```sh
.venv/bin/python -m src.research_data NFLX
```

After NFLX succeeds and only if desired, run the same command for `VT` (global equity) and `LQD` (USD investment-grade corporate credit) individually. LQD is a credit proxy and cannot establish exposure to the entire investment-grade bond market. Each uncached symbol uses one request. A cached run makes zero network requests. Reserve `--refresh` for an intentional new capture and stop if Alpha Vantage reports a provider notice. No paid endpoint is required by the demo. The app excludes the open month and preserves the raw close, adjusted close and dividend separately. Later-adjusted observations cannot serve as the January executable price or a point-in-time backtest. Avoid adding dividends again to adjusted-close returns. Keep these snapshots local under applicable terms. [Alpha Vantage docs](https://www.alphavantage.co/documentation/) · [Usage limits](https://www.alphavantage.co/support/) · [Terms](https://www.alphavantage.co/terms_of_service/)

**SEC EDGAR.** Add a local `SEC_USER_AGENT` with a project name and your real contact email in `.env`, for example `SEC_USER_AGENT="BoilerPortfolio YOUR_EMAIL_ADDRESS"` with the placeholder replaced. Then run:

```sh
.venv/bin/python -m src.research_data sec-nflx
```

This makes separate submissions and Company Facts requests on a cache miss. It checks the exact Netflix FY2025 10-K accession, acceptance instant, and annual USD fact periods before caching. It shows selected facts for source review and does not change DCF inputs. [SEC read APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) · [Fair access](https://www.sec.gov/about/developer-resources)

## Review a genuine AI finding

1. Choose **Challenge assumptions**, **Find missing evidence or a contradiction**, or **Propose a financial scenario**. The prompt includes the active historical packet, source excerpts and limits.
2. If API access fails, download the exact prompt and evidence packet. The prompt already embeds the evidence. Run it in Purdue's web interface or an actual generative AI service, then paste the genuine unedited response under **Advanced and audit → Manual research**. Enter the exposed provider and model and confirm provenance. The app timestamps the receipt and uses the same validator as the API route.
3. Check the original response, guard result, disclosures and deterministic financial data. Record **Accepted**, **Corrected**, **Rejected**, or **Unresolved**, with the specific independent check and reasoning. Keep a genuine challenged or corrected finding for the course evidence. Source IDs alone cannot establish factual accuracy.
4. For a scenario, verify and accept the exact proposed change, then click **Approve and run this scenario**. For a correction to the proposed adjustment itself, record the correction and request a fresh scenario. The comparison changes only the structural case and uses the existing financial engines. An applied scenario has its own case version and needs fresh AI review. Change a financial input or return to the base case to discard the active comparison.
5. Download the private review log before closing the session. It preserves the prompt, original output, evidence, route, model, UTC receipt and review times, guard results, dispositions, and approved scenario execution. Inspect the log before sharing. Save private exports under the ignored `private/` directory if storing them in this repository.

The manifest entry for the load-bearing AI call is `src/ai_review.py::request_challenge`. Its qualitative task is to link company disclosures to an independently testable weakness in the valuation or portfolio case. The system-use review stays pending when AI evidence is absent, stale or unresolved. The committee retains both decisions and live authorization remains zero.

## Export a research case

Use **Download financial case snapshot** to save the active historical inputs, mandate, source/model versions, and calculated outputs as versioned JSON. This is separate from the private AI review log. The schema provides a starting point for saved-case storage and restoration in Stage 4. Stage 3 keeps the working case in the session and offers explicit export.

Purdue GenAI Studio provides qualitative AI review. Financial data come from the frozen, source-tagged January evidence. A Purdue connection failure leaves the active financial case, any approved comparison, and prior review records available.

## Evidence and pending checks

- [Stage 3 executed output](outputs/stage3-validation.md), [Stage 2 original evidence](outputs/stage2-validation.md), and [starting evidence](outputs/stage2-baseline.md).
- [Source and assumptions ledger](data/sources-and-assumptions.md), [data-provider plan](docs/data-provider-plan.md), [Stage 4 financial data plan](docs/stage4-financial-data-plan.md), and [development history](docs/development-log.md).
- [Evidence graph](docs/evidence-graph.md), [interface audit](docs/interface-audit.md), and [failure budget](docs/failure-budget.md).

A real account-authenticated smoke-test completion was reported by the student. The student also verified live monthly retrieval for NFLX, VT and LQD and the exact-accession SEC snapshot. The case-specific AI finding and student challenge, independent README-only cold run, and student-locked experiment remain pending.

## Stage 4 workspace

From this folder, use the Python environment where the pinned packages are installed:

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m src.local_settings
```

Use the same interpreter as the successful Stage 3B provider test if your environment is outside `.venv`. For the offline case, launch with `.venv/bin/python -m streamlit run app.py` without setting provider credentials. Open the local URL printed by Streamlit.

- **Executive Overview** puts the proposed action, system-use status, binding limits, price versus valuation and allocation up front.
- **Company Analysis** shows reconciled filing facts, operating and cash flow margins, forecast statements, cash bridges, sensitivity, and editable operating-case assumptions.
- **Portfolio Intelligence** edits the mandate, reference and funding trade. **Risk & Scenarios** compares the active calculation with a held scenario. These pages share the same inputs as the Overview and AI evidence.
- **Market Research** consumes private adjusted closes for separate 36- and 60-return windows, historical risk, and a funded VT/LQD comparison. Starting allocation is retrospective. The proxy uses global equity and U.S. investment-grade corporate bonds. The January decision has its own untouched data boundary.
- **AI Research Copilot** retains the current case version, guard checks, human disposition and explicit scenario approval. Manual fallback and separate review logs are available.
- **Data & Validation** shows provider and cache status and supports confirmed, per-dataset refresh. Version-two January case files restore validated inputs and recalculate. Case export includes results for review. An imported result or AI approval does not grant clearance. The sidebar reset requires confirmation.

### Browser walkthrough

1. Open **Executive Overview**. The default case should show a **$86.12** close, **$50.05** base valuation, **−$183,613.40** incremental structural P&L, and **$0 live authorization**.
2. In **Risk & Scenarios**, hold the active case, then adjust an illustrative position or sleeve shock. Check the held-versus-active comparison and return to the Overview to confirm propagation. Use the sidebar confirmation to reset.
3. Open **Market Research** and switch from 36 to 60 months. With the private snapshots available you should see 37 and 61 aligned prices, respectively, charts with hover and zoom, and risk matrices. An offline reviewer without snapshots gets the unavailable state and can continue through the January pages.
4. Open **Data & Validation**, export a case file, edit a mandate input, then restore the export to verify deterministic recalculation. The private AI review log is handled separately. Avoid a live refresh unless you intend to consume a provider request.
5. In **AI Research Copilot**, inspect the current case and exact prompt. Conduct and record the genuine financial review yourself. The redesign did not send a live request or complete a student approval.

See [Stage 4 validation results](outputs/stage4-validation.md) for the executed tests, browser limitation, and remaining review.

### Dark-terminal visual acceptance

Restart Streamlit after a theme configuration change. At 100% browser zoom, check the dashboard in a laptop-sized window near 1280 × 800 and again near 1440 × 900:

1. In **Executive Overview**, check the dark navy canvas, distinct left sidebar, teal active item, and grouped metric rows. The proposed action, committee status, intrinsic value, binding gates and zero authorization should be readable before a long scroll. Check for ellipsis or horizontal overflow in the metric values.
2. Visit all seven sidebar pages. Verify text, charts, tables and forms use the same palette and that the active navigation item changes. Muted red identifies failed gates, and amber identifies unresolved review or warnings. Text labels carry the meaning when color is unavailable.
3. Open **Company Analysis** and change a supported valuation assumption. Return to Overview and verify the valuation and eligibility update. Hold a comparison in **Risk & Scenarios**, then use the sidebar's confirmed reset.
4. On **Market Research**, switch 36/60 months, hover and zoom the charts, and check the axes, legend, drawdowns and risk matrices. Confirm the later retrieval date and adjusted-return label remain visible. With no private snapshots, check that the unavailable state replaces analytics cleanly.
5. In **Data & Validation**, download and restore a case and check the resulting figures. A refresh requires explicit confirmation and should retain the last good cache on a failed request. In **AI Research Copilot**, distinguish local credential configuration from a completed request, and inspect source review and fallback before sending the genuine research request.

### Stage 4B research briefing and conversations

The Overview shows actual versus required limits, the structural budget comparison, exact allocation weights, and direct routes into valuation, risk, and research. The Company Analysis trend uses FY2023–24 comparatives from the FY2025 SEC filing and FY2025 reported facts reconciled to the private SEC cache when present. Market Research shows realized security and portfolio metrics separately, with overlay deltas against the VT/LQD proxy.

In **AI Research Copilot**, select a suggested question or send your own from the chat box. The app chooses the research approach from the question. An override is available under **Advanced and audit → Manual research**. The default is the previously verified model, **gpt-oss:120b**, unless you set a specific account model in `GENAI_MODEL`. The authenticated model-list button checks access on request. The app caps attempts at 20 per rolling minute per process, including model-list checks, and does not retry automatically.

**New chat** starts a fresh conversation. Open **Advanced and audit → Research records** to reopen older conversations or download the review log. The calculation-first path can reuse a preceding validated interpretation and its figures from the same thread and unchanged case. The strict challenge path uses up to three earlier validated questions. Private prices, analyst notes, and updated research stay out of the January prompt. Referenced figures are rendered directly from the approved evidence, and unverified model text remains labeled. For a supported scenario, inspect the deterministic preview, record independent verification and acceptance, then explicitly apply it. Use **Advanced and audit → Manual research** with the exact displayed prompt when needed.

Browser check at laptop width: confirm the reference/proposed labels, tooltip percentages, and dataset legend do not collide; small sleeves show exact values in the table. Verify that the Market Research view switches both chart and metrics between portfolio and asset series. In Copilot, start a new conversation and inspect the exact prompt before sending your genuine financial question. See [Stage 4B validation](outputs/stage4b-validation.md).

### Stage 4C browser acceptance and citation recovery

After restarting Streamlit, check at 100% and 125% browser zoom in a laptop-sized window near 1280 × 800. If needed, repeat at 1440 × 900. Portfolio Intelligence and the Overview allocation details should show two independent allocation tracks with room between them, and each set of exact weights below its own track. Verify that the abbreviated dollar KPIs fit and that their help icons show the full amounts. Overview should show the added structural loss, the permitted loss, and the over-budget amount. Market Research should describe the historical risk/return trade-off for the selected 36- or 60-month window. Check that the Copilot's **New chat** button reads in full.

To inspect the preserved failed Purdue turn, open **AI Research Copilot → Advanced and audit → Research records** and select the private export. If Streamlit was restarted, the preserved copy is under `private/validation/`. Select **Correct source references** to move exact, misplaced metric IDs to the metric list and cite their known owners. This runs locally with no additional provider request. The original response and exact prompt remain accessible. A recovered active finding still requires human review; an imported archive is validation evidence only and cannot count as a live completion or activate a scenario. Completely unknown citations and unsupported narrative figures stay blocked. See [Stage 4C validation](outputs/stage4c-validation.md).


### Stage 4D browser acceptance

1. Open **Research Copilot** and confirm there is one primary chat box. Start with a suggested question or type a question, then send a follow-up. Confirm that both questions and answers appear in order.
2. Expand **Supporting sources** on the answer. Check readable source labels and links, and that inline financial figures match their sources. An answer that passes automated checks still needs independent analyst review.
3. Open **Review AI findings** and confirm that scenario preview and approval stay with their source answer. Exact prompts, original output, financial sources, connection checks, manual research, and exports remain available in the detail sections. Check that **New chat** starts an empty thread and that Research records can reopen a prior conversation.
4. Without Purdue credentials, select a suggested question and confirm it becomes a manual draft without a provider request. The January Overview and later-vintage Market Research remain available on their existing terms.

### Stage 4E: Research a decision with financial tools

Open **Research this decision** from Executive Overview, then select **Investigate from the committee briefing**, or type a question in Research Copilot. Purdue can answer directly or request one approved read-only calculation. Python validates the case, tool and parameters before returning exact reported figures, valuation, binding requirements or a bounded structural stress preview. Available tool results appear separately from the AI's interpretation. Review the complete tool transcript under **Validation and original response**. The tool result still requires interpretation, and a preview leaves the case unchanged. Applying a matched scenario still requires independent verification and a separate analyst action.

An unsupported or stale tool request is blocked. If interpretation fails after Python has calculated the result, the application retains the result and original trace without automatically retrying. January research tools do not access files, external datasets or the later-vintage market snapshots. [Capability audit](docs/stage4e-product-audit.md) · [Quality questions and validation](outputs/stage4e-validation.md)


## December 7 product walkthrough

From the repository root, run `python3 -m src.local_settings` for Purdue using your ignored local configuration, or `python3 -m streamlit run app.py` for offline financial analysis. Use `.venv/bin/python` instead of `python3` if you installed the dependencies there.

In Research Copilot, ask why the investment does not qualify, how profitable Netflix is, or how much downside the proposal adds. BoilerPortfolio shows the Python results even if Purdue is unavailable. A follow-up such as “Explain that in simpler terms” can retain the previous verified structure and exact figures. AI interpretation still requires independent financial review. Choose **Challenge the valuation** to exercise the stricter, load-bearing research path in `src/ai_review.py::request_challenge`. A supported scenario still requires independent review and explicit approval before applying.

Market Research can open a separate Copilot conversation scope with its selected historical comparison. The results are calculated from adjusted closes and displayed locally. Share only permitted aggregate results with Purdue using the explicit checkbox. See the [December 7 validation and browser checklist](docs/december-7-validation.md).

### Compare Purdue models

In **Research Copilot → Advanced and audit → Provider connection**, select **Check Purdue connection and list model IDs**. The picker uses that account's authenticated list. A choice applies only to the current Streamlit session. Each completion records the served model ID when Purdue reports it.

To run an equal-input benchmark, stop other use of the same Purdue account and allow the previous minute's request window to clear. From the repository root:

```sh
python3 -m tools.benchmark_purdue --list
```

Copy the exact available IDs for GPT-OSS 120B, Gemma 4 26B-A4B, and the advertised Qwen 27B model. A display name alone does not confirm API access. Wait at least one minute after listing if there was other account activity, then run:

```sh
python3 -m tools.benchmark_purdue --models 'GPT_OSS_ID' 'GEMMA_ID' 'QWEN_ID'
```

Replace all three placeholders with the authenticated IDs. The comparison uses one catalog request and up to 15 sequential completions. Use the same Python that runs BoilerPortfolio. The private output includes exact prompts, original answers, requested and served IDs, automatic verification, and completion times. The simplified follow-up uses fixed prior context to hold inputs equal across models. It is separate from the live conversation check and the Locked Changed-Input Record.

Review each candidate answer for financial accuracy, numerical grounding in the displayed Python results, conversational quality, and instruction following. Use 0 for material failure, 1 for partial fulfillment, and 2 for fully meeting the question and evidence. Automatic verification is reported separately. Eliminate models with material financial errors. Prefer reliable verification and grounded interpretations, then use conversational quality and median completion time to distinguish otherwise comparable models. A single small run supports a provisional choice.


### Reconstructed workspace review

From the repository root, run `python3 -m src.local_settings` to use Purdue or `python3 -m streamlit run app.py` for offline finance. Use `.venv/bin/python` if that is where you installed the dependencies. Restart the app after changing its theme. Open the Local URL shown in Terminal.

In Chrome set zoom to 100% and use the responsive viewport control to set 1440 × 900. Start on Executive Overview and verify that the Netflix date, decision, valuation range, additional stress loss, risk limit, and valuation-only reconsideration threshold fit comfortably. Then review Company Analysis charts, Portfolio Intelligence funding and allocation, both Market Research windows, the Risk & Scenarios chart, the Copilot, and Data & Validation. Check chart labels, value wrapping, sidebar navigation, source links, and the effect of a practice input change. Reset to January defaults afterward. Keep this practice check separate from the assigned Locked Changed-Input Record.

In the Copilot, ask about the proposed downside and then ask to explain it more simply. The first answer should show the main four stress figures, and the follow-up should refer to the same figures without repeating their display. Look under **Full financial results** and **Supporting sources** for the exact inputs and provenance. Keep any live output and independent review private. See the [reconstruction validation record](docs/presentation-validation.md).

### Advanced decision tools

- **Executive Overview → Investment reconsideration** separates the price threshold, intrinsic value target, and maximum funded position under modeled portfolio limits. The maximum is an analytical sizing boundary, with no trade authorization.
- **Risk & Scenarios → Calculate scenario preview** compares the active case with hypothetical inputs. **Reset scenario preview** clears the comparison. Preview assumptions and the historical quote remain separate. Do not preview the input designated for the official experiment.
- **Research Copilot → Challenge the valuation** asks for a credible higher-value and lower-value case and a filing disclosure for each. Expand **Numerical verification** when a response supplies numerical claims. It matches each quantity to its named metric, units, and source. Qualitative reasoning still requires independent review.

### Student-led Locked Changed-Input Record

In **Data & Validation → Locked Changed-Input Record**, work independently with AI off. Enter your own change, expected direction and magnitude, rationale, and expected investment decision effect without previewing the designated change. Lock and download the prediction.

Save the exact downloaded file as `docs/locked-changed-input.json`. Commit that file and push your prediction commit to the course GitHub repository **before** running the designated calculation. The app needs a GitHub `origin`, the same repository checked out locally, and terminal access to its GitHub branch. A local SHA or timestamp alone cannot unlock the calculation.

Upload the exact committed file, enter the full commit SHA and GitHub branch, and select **Verify GitHub and run designated change**. The app checks the file bytes in the named commit and that the commit is reachable from the branch currently reported by GitHub. If the branch tip is missing locally, fetch it and retry. The result contains the comparison and the verified pre-run commit. Preserve both exports and use them to complete the course validation record. If the app cannot verify the GitHub branch, it stops before calculating the changed case.

See [advanced decision validation](docs/advanced-decision-validation.md) for known answers, test coverage, and data-monitor limitations.
