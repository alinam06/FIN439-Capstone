# BoilerPortfolio | Validation and AI-use record

**AI use.** I used ChatGPT for project planning, financial explanations, prompt development, and writing assistance. Codex assisted with implementation, debugging, testing, and documentation. Claude evaluated the application, recommended validation improvements, and provided a separate Netflix valuation challenge. Purdue GenAI Studio supplied integrated financial research and valuation challenges using `gpt-oss:120b`.

**Ownership and purpose.** I am responsible for the financial judgments and recommendations. BoilerPortfolio is an educational project and does not constitute investment advice.

**Frozen application:** `5f03328` · **Decision case:** January 23, 2026 post-filing retrospective.

## Material AI interaction record

[Detailed interaction and disposition ledger](ai-interaction-ledger.md)

| Tool | Exposed model and interaction date | Contribution and disposition |
|---|---|---|
| ChatGPT | I reported using “ChatGPT 6.2 Sol.” Historical interaction dates and model labels by use are unconfirmed. | I used it for planning, financial explanations, prompt development, and writing assistance. The record does not identify which individual suggestions I kept or revised. |
| Codex | The interface displays GPT-6.2-Sol for the December 9, 2026 documentation correction. Historical model labels and interaction dates by use are unconfirmed. | Codex assisted with implementation, debugging, documentation, and testing, including execution of the documented automated suite. This interaction updates documentation only. |
| Claude | Historical model label and interaction dates are unconfirmed. | Claude evaluated the application and recommended validation and decision-support improvements. The record does not identify which individual suggestions I adopted. |
| Purdue GenAI Studio | `gpt-oss:120b`. The valuation challenge response was recorded December 7, 2026 at 9:29:10 p.m. EST. | I corrected the content amortization reasoning at 9:46:24 p.m. EST. I made no model change from this response. [Independent AI review](independent-ai-review.md) |
| Claude | Claude Sonnet 5.5 Medium, December 9, 2026, approximately 10:15 a.m. EST. | Separate valuation challenge. The full response is preserved. I reviewed the financial claims, accepted supported findings, corrected the stress-budget arithmetic and qualified unresolved assumptions. No model inputs or investment recommendations changed. [Independent comparison](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/independent-ai-comparison.md) |

My independent AI-off prediction and my filing-based correction are documented separately. The Purdue–Claude comparison identifies verified claims, financial reasoning errors and my dispositions. The complete Claude response is preserved. My assessment leaves the financial model and investment recommendation unchanged. [Independent AI comparison](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/independent-ai-comparison.md) The Purdue benchmark and the documented accounting correction serve different validation purposes.

## Load-bearing AI and controls

[`src/ai_review.py::request_challenge`](../src/ai_review.py#L486) gives the Purdue model an analyst question, a case version, approved filing excerpts, forecast assumptions, portfolio constraints and calculated results, and relevant same-case context. It returns a source-linked qualitative challenge, its potential decision effect, and an independent check. For supported scenarios it can suggest bounded changes. This component tests whether the disclosures support the economic reasoning behind the valuation. The financial engines determine value, funded risk, and eligibility.

The response checks require a valid structure, approved references, and a matching case. [Numerical verification](../src/numeric_evidence.py) checks the named metric, source, units, and declared precision. The application withholds unverified interpretations while preserving available calculations. Scenarios remain previews unless explicitly approved after analyst verification. Neither the model nor a passed check can authorize an investment. The [Copilot validation report](copilot_reliability_validation.md) documents recovery, case isolation, and manual fallback.

## Reuse and checkpoints

| Checkpoint | Financial change and evidence |
|---|---|
| `8796157`, December 5 | Preserved Project 1’s Netflix discounted cash flow, financial statements and bridges from `28ddb59`, and Project 2’s long-only allocation and portfolio risk methods from `7c8cbb7`. Recorded original known answers before integration. [Starting results](../outputs/stage2-baseline.md) · [Reuse map](reuse-and-repair.md) |
| `53c69cb`, December 5 | Carried dated per-share values into funded portfolio repricing. Added an explicit operating-cash deduction and funded the purchase and two-sided fees from the same sale. Tested the bridge, post-cost weights, and independent stress reconciliation. [Executed integration checks](../outputs/stage2-validation.md) |
| `5f03328`, December 7 | Unified Copilot’s read-only financial tools, validated scenario inputs, and protected calculated results during AI failures. The frozen financial baseline reconciled and all 81 tests passed. [Reliability validation](copilot_reliability_validation.md) |

## Financial data integrity

- **SEC EDGAR.** Netflix’s FY2025 Form 10-K, accession `0001065280-26-000034`, was accepted January 23, 2026 at **16:06:33 ET**. The December 5, 2026 **20:24:50 UTC** Company Facts retrieval matched revenue of **$45,183.036 million**, operating income of **$13,326.603 million**, year-end cash and equivalents of **$9,033.681 million**, and operating cash flow of **$10,149.273 million**. The filing’s USD thousands and the API’s USD are converted to USD millions. The **$86.12** January 23 **16:00 ET** regular close is in USD per post-split common share and precedes the filing. Equity value uses a diluted-share proxy. [Filing detail](https://www.sec.gov/Archives/edgar/data/1065280/000106528026000034/0001065280-26-000034-index.htm) · [Reconciliation and source conventions](../data/sources-and-assumptions.md)
- **Alpha Vantage.** The separate monthly cache audit covered **294 NFLX**, **221 VT**, and **292 LQD** completed observations through November 30, 2026. Retrievals were December 5 at **20:22:48**, **20:23:33**, and **20:23:39 UTC**, respectively. Return calculations use adjusted closes and do not add distributions again. The later vintage may incorporate historical adjustments and does not establish January availability or a live quote. Private snapshots stay outside the repository and January decision. [Executed cache audit](../outputs/stage3-validation.md#student-executed-live-retrieval-and-local-cache-audit--december-5-2026)
- **Evidence classes.** Filed statements and dated prices are observations. The standalone transaction boundary, discount rate, terminal economics, reserve, shocks, and mandate are assumptions. Intrinsic values, funded losses, and eligibility are model outputs. AI readings of disclosures are interpretations subject to independent review. [Claim-to-evidence map](evidence-graph.md)

## Executed financial checks

| Test | Expected behavior | Actual result and outcome |
|---|---|---|
| Original valuation and equity bridge | Reproduce the known answers, tie financial statements, and deduct $5 billion of operating cash only from equity value. Record the Brazil deposit once. | **Pass.** Original all-cash base **$51.20** falls to **$50.05**, about **$1.16** per share, with enterprise value unchanged. The **$700 million** deposit is modeled in 2026 only. [Known-answer tests](../tests/test_finance.py) · [Bridge results](../outputs/stage2-validation.md) |
| Classroom benchmark, funding and stress | Reproduce the inherited 60/40 example. Sale proceeds must cover purchase and turnover fees, and the loss must reconcile to post-stress NAV. | **Pass.** Classroom reference reproduced **6.65%** net return and **10.46%** volatility. The sale of **$250,500.50** covers the **$250,000** purchase and **$500.50** in fees. Reference and proposed losses were **$300,000** and **$483,613.40**, a difference of **$183,613.40**. These classroom annual metrics do not estimate forward Netflix risk or return. [Funding and stress tests](../tests/test_finance.py) · [Frozen results](../outputs/stage4-validation.md) |
| Sensitivity, constraints and reversal | Valid local sensitivities should respond in the expected direction. Reject invalid terminal assumptions and fail closed where no supported reversal exists. | **Pass.** The known-answer grid increased value with higher growth and reduced value with higher WACC. The **15%** hurdle requires about **$99.04** of value at the quote, above the **$69.16** ceiling of the tested growth-shift range. With the base value fixed, **$43.51** is the highest qualifying whole-cent quote. The modeled purchase cap is about **$136,156**, constrained by the **$100,000** additional stress-loss budget. Neither threshold grants authorization. [Decision-tool tests](../tests/test_decision_tools.py) · [Reversal evidence](advanced-decision-validation.md) |
| Cross-component failure and independent veto | Reject incompatible shared inputs before using issuer values. A favorable issuer signal must not override portfolio constraints. | **Pass.** A pre-split basis and a tenfold reference-price error were blocked. A synthetic issuer uplift changed portfolio stress P&L as expected, while separate binding limits still blocked eligibility and clearance remained zero. [Interface audit](interface-audit.md) · [Integration tests](../tests/test_finance.py) |
| Invalid inputs and API failure recovery | Reject unfunded purchases and invalid scenarios. Failed requests should preserve a valid cache or calculated result and never apply an unauthorized scenario. | **Pass in automated fixtures.** Invalid trades and scenarios were rejected. Mocked timeout, rate limit, malformed responses, and failed data refresh exercised recovery and preservation. [Data adapter tests](../tests/test_research_data.py) · [AI transport tests](../tests/test_ai_review.py) · [Copilot recovery tests](../tests/test_copilot_reliability.py) |

## Official Locked Changed-Input Record

The [unchanged AI-off prediction](locked-changed-input.json) records a lock at **14:41:56 UTC on December 8, 2026**. GitHub prediction commit [`9262451f8ac42e0fd413d76d2864351975074acd`](https://github.com/alinam06/FIN439-Capstone/commit/9262451f8ac42e0fd413d76d2864351975074acd) was timestamped **14:46:48 UTC**. The [executed result](locked-changed-input-result.json) records GitHub verification at **14:53:01.381459 UTC** and execution at **14:53:01.382462 UTC**. The embedded prediction matches the committed record. The result was committed afterward in `0f354bc`.

| Item | Independent prediction and executed result |
|---|---|
| Single input | Long-run growth increased from **3% to 5% annually**. |
| Expected | I predicted **+$25 per share** from a narrower discount spread and expected no investment authorization. |
| Actual | Value rose from **$50.05 to $60.85**, an increase of **$10.80 per share**. I overestimated the magnitude by **$14.20**. |
| Decision effect | Direction and decision matched. The $86.12 reference close still exceeded intrinsic value. The additional structural stress loss remained **$183,613.40**, and authorization stayed **$0**. |

At **9% WACC**, the terminal discount spread narrowed from **6% to 4%**. The model also funds terminal growth through reinvestment equal to growth divided by terminal ROIC. At a fixed **15% ROIC**, reinvestment rose from **20% to 33.3%** of after-tax operating profit. Terminal free cash flow fell about **15%** despite higher terminal operating profit, partially offsetting the narrower spread. The forecast-period cash flows and equity bridge were unchanged. This explains why the actual increase was smaller than expected. [DCF method](../src/valuation.py#L161)

## Independent AI challenge and correction

On December 7, 2026 at **9:29:10 p.m. EST**, Purdue’s `gpt-oss:120b` argued that faster content amortization and continued subscriber growth could raise Netflix’s intrinsic value. The response passed the automated checks. At **9:46:24 p.m. EST**, I marked it **corrected** after checking the FY2025 filing. Netflix already accelerates amortization and expects, on average, to amortize over 90% of a content asset within four years of its first availability. Certain cash payments precede expense recognition.

My correction distinguished the timing of reported expense from the timing of actual cash payments. Faster recognition alone generates no incremental cash flow. Higher value would require evidence of improved cash economics, such as higher receipts or lower cash costs. The automated checks did not identify the reasoning weakness. I changed the interpretation and left the **$50.05** base value and **$0** authorization intact. The original question and response, source verification, exact timestamps, and my verbatim correction are in the [independent AI review](independent-ai-review.md).

## AI reliability and robustness

- **Automated suite:** Codex ran the frozen suite, and 81 tests passed. This covers known answers and controls, including safeguards exercised with synthetic inputs.
- **Mocked Copilot benchmark:** **18/40 → 31/40** strict passes using the same 40 questions, fixtures, and scoring.
- **Genuine live Purdue benchmark:** **4/15** strict passes on December 7 using `gpt-oss:120b`. All **15/15** turns preserved the active financial case.

Nine live turns failed numerical or financial guards. Their submitted structured values matched the deterministic metrics. Seven supplied exact values with fewer declared decimal places, one declared excessive precision, and one attached the correct capex amount to the wrong internal source ID. Correct figures did not guarantee sound interpretation. Some withheld replies misstated the price comparison or issuer cap. In the base-case WACC turn, an accepted interpretation said the recalculated value was unavailable, while the deterministic preview showed **$60.53**. Calculated figures remained available on rejected turns, although some required opening the full results. These outcomes support supervised use and review of the prose against the actual calculations. [Benchmark method and mocked evidence](copilot_reliability_validation.md)

## Independent README-only cold run

On December 9, 2026, an independent classmate tested BoilerPortfolio using the GitHub README instructions without additional assistance from me.

| Evidence | Recorded result |
|---|---|
| Reviewer | Independent classmate |
| Date | December 9, 2026 |
| Operating system | macOS |
| Python version | 3.14.4 |
| Repository version | Most recent published commit at the time of testing, as reported by the reviewer |
| Start and finish | 5:55–5:59 |
| Elapsed time | Approximately four minutes |
| Commands attempted | 7 |
| Dependency installation | Successful |
| Automated tests | All tests reported passed |
| Application launch | Successful |
| Financial outputs | Investment recommendation, reference close, base intrinsic value, portfolio downside and investment reconsideration information |
| Errors | None reported |
| Additional assistance | None reported |

The reviewer found the README clear and easy to follow but suggested including instructions for opening the terminal on different operating systems. I addressed this feedback by adding macOS, Windows and VS Code terminal instructions.

The cold run supports application reproducibility and usability. The reviewer did not provide the exact commit hash, individual commands, test count or numerical financial outputs. Therefore, I do not claim independent verification of every financial result.

[Independent cold-run record](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/cold-run-record.md)

## Limitations and recommendation

**Authorize $0 for Netflix. Revise before formal system approval, with supervised research permitted.** The standalone valuation depends on forecast cash flows, the operating-cash allowance, discount and terminal assumptions, and transaction exclusions. January information cannot establish present conditions. Later research does not establish forward Netflix covariance, expected return, or portfolio liquidity. The committee would need dated holdings and issuer look-through, eligible instruments, reserve assets, executable prices and costs, and an approved mandate. A public Streamlit deployment can present the frozen analysis without credentials. Live Purdue use and private market research require configured, authorized access.

The completed independent cold run supports reproducibility and usability. For formal approval, I would still require agreement on intended use and material assumptions, further AI reliability improvements, and a review procedure for AI claims, source timing, and changes to the case. For a new investment, require the valuation and funded loss thresholds to pass together and execution evidence to be complete. The committee retains responsibility for both decisions. [Decision memo](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/decision-memo.md) · [Failure budget](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/failure-budget.md)

Earlier checkpoint reports preserve status and ownership wording as recorded at the time. This record governs current submission status. Application-level eligibility and review status describe current case checks. My committee recommendation separately permits supervised analysis while requiring revision before formal approval. [Submission and rubric crosswalk](submission-manifest.md)

### Frozen January calculation trace

| Finding | Input and calculation | Executed evidence |
|---|---|---|
| $86.12 reference and $40.97 / $50.05 / $59.17 / $14.41 intrinsic estimates | January regular-session close and post-filing case from the integration packet. FY2025 opening statements and scenario inputs feed projected FCFF, terminal reinvestment and the post-split cash/debt/share bridge. | [Source ledger](../data/sources-and-assumptions.md) · [Valuation implementation](../src/valuation.py) · [January output](../outputs/stage4-validation.md) |
| 41.89% downside and 15% hurdle | Unrounded base value divided by $86.12 minus one. Required value is $86.12 × 1.15 = $99.038. The maximum qualifying whole-cent price is $43.51. | [Executed reversal checks](advanced-decision-validation.md) |
| $250,000 purchase, $250,500.50 sale and $500.50 cost | Five percent of initial NAV funded from global equities. The sale funds the purchase and both sides of turnover. | [Portfolio engine](../src/portfolio.py) · [January output](../outputs/stage4-validation.md) |
| $300,000 baseline, $483,613.40 proposed, $183,613.40 added loss | Frozen sleeve shocks and the $14.41 issuer mark enter the same funded repricing model. Against $100,000 of permitted incremental loss, the shortfall is $83,613.40. Maximum modeled risk-compatible purchase is approximately $136,156. | [Portfolio interface](../src/integration.py) · [Sizing and stress check](advanced-decision-validation.md) |
| $0 authorization | Valuation and incremental stress both fail. Mandate, look-through, liquidity, execution and transaction scope also remain open. | [Decision memo](decision-memo.md) · [January output](../outputs/stage4-validation.md) |

The default screen’s **Defer pending verification** is a case-level review status. **Pending committee judgment** can appear after applicable AI findings are reviewed. Neither is committee approval. My system-use request remains revision before formal approval with supervised research and scenario analysis permitted.

The Purdue–Claude comparison evidence serves a different purpose from the authenticated multi-model benchmark. The Claude turn occurred December 9. Its hurdle and terminal reinvestment observations reconcile, while the reported stress-budget overage required correction and the cash exclusion is an economic assumption. The complete response is preserved, including the overage error. I reviewed the findings and recorded my dispositions without changing the financial model or committee recommendation. [Independent comparison](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/independent-ai-comparison.md)
