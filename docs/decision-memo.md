# Decision memo | Netflix and BoilerPortfolio

**AI use.** I used ChatGPT to draft development prompts, Codex to build, test, and document BoilerPortfolio, and Purdue GenAI Studio to challenge the financial analysis. The available project record does not identify a specific contribution from Claude.

**Ownership and purpose.** The analysis and recommendations are my own. This project is for education and does not constitute investment advice.

**To** Investment Committee · **From** Financial Analyst · **Date** December 8, 2026

## Recommendation

**Investment — Do not initiate the proposed $250,000 Netflix position.** The January 23 reference close of $86.12 exceeds the $50.05 base value, implying 41.89% downside versus a 15% required upside. The proposed trade adds $183,613.40 of loss in the severe stress scenario, above the $100,000 limit. Authorize **$0**.

**System use — Revise before approval for decision use.** Permit supervised research and scenario analysis, with an analyst checking material inputs, calculations, and AI interpretations. Defer formal approval until an independent reviewer reproduces the baseline from the README and the committee agrees on which outputs it will rely on.

## Mandate and information boundary

BoilerPortfolio helps analysts and portfolio managers bring issuer valuation and portfolio risk together for committee review. The illustrative five-year, $5 million mandate starts at 60% global equity and 40% investment-grade bonds, with no direct Netflix holding or leverage. The proposed purchase represents 5% of starting assets. The modeled policy includes an 8% direct issuer cap, a 35% bond floor, a 5% liquidity reserve requirement, and a 2% incremental stress-loss limit.

This retrospective uses information available at the January 23, 2026 post-filing cutoff, **4:06:33 p.m. ET**. The **4:00 p.m.** post-split close is a reference quote. Later market research is separate and does not enter the January decision. [Sources and assumptions](../data/sources-and-assumptions.md)

## Corporate valuation and portfolio impact

Netflix reported FY2025 revenue of **$45.18 billion**, up **15.9%**, operating income of **$13.33 billion** at a **29.5%** margin, and operating cash flow of **$10.15 billion**. Content spending and the timing of payments matter for cash generation. Brazil non-income tax assessments remain a risk. [Netflix FY2025 Form 10-K](https://www.sec.gov/Archives/edgar/data/1065280/000106528026000034/nflx-20251231.htm)

The standalone DCF discounts 2026–2030 free cash flow to the firm. Base assumptions are **9% WACC**, **3% terminal growth**, and **15% return on incremental terminal investment**. The forecast normalizes the **$619 million** cumulative Brazil charge, models the **$700 million** deposit once as a cash outflow, and excludes the Warner Bros. Discovery transaction. The equity bridge reserves **$5 billion** of operating cash and uses a post-split diluted-share proxy. Low, base, and high values are **$40.97, $50.05, and $59.17** per share. Severe deterioration yields **$14.41**. [Valuation and sizing evidence](advanced-decision-validation.md)

The severe issuer value determines the Netflix price shock in the portfolio model. Selling **$250,500.50** of global equity funds the proposed purchase and **$500.50** of two-sided trading costs. Approximate post-trade weights are **55% global equity, 40% bonds, and 5% direct Netflix**. Under the same equity and bond shocks, modeled loss increases from **$300,000** to **$483,613.40**. This instantaneous stress test is separate from the five-year return objective. [Frozen decision results](../outputs/stage4-validation.md)

## Validation and independent judgment

All **81 automated tests passed**, including rejection of incompatible price or share-basis inputs. Mocked Copilot performance improved from **18/40 to 31/40**. The genuine Purdue benchmark passed **4/15** strict checks, and all 15 turns preserved the active case. The AI argued that faster content amortization could lift value. I checked the filing and corrected that reasoning. Netflix already accelerates amortization, and faster expense recognition does not itself improve free cash flow. The automated checks accepted the response, while my review left the valuation and decision unchanged. [Independent AI review](independent-ai-review.md) · [Benchmark evidence](copilot_reliability_validation.md)

In the official locked test, I predicted a **$25** increase from raising terminal growth from **3% to 5%**. Value rose **$10.80**, from **$50.05 to $60.85**. At fixed terminal ROIC, required reinvestment rose from **20% to 33.3%** of after-tax operating profit, offsetting part of the narrower discount spread. The direction was correct and the investment decision held. [Locked prediction](locked-changed-input.json) · [Executed result](locked-changed-input-result.json)

## Committee request

Maintain **zero direct authorization**. At the modeled base value, **$43.51** is the highest whole-cent price that meets the valuation hurdle. Approximately **$136,156** is the maximum purchase under the modeled portfolio limits, including funding and costs. Reopen only after both tests pass and the analyst verifies the mandate, issuer look-through, liquidity, execution price and costs, and transaction scope. Annual Netflix risk estimates remain unavailable. Limit system use to supervised analysis while independent cold-run evidence is pending. The committee owns both final decisions.
