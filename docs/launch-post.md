# Launching BoilerPortfolio — AI Investment Intelligence

**AI use.** I used ChatGPT for project planning, financial explanations, prompt development, and writing assistance. Codex assisted with implementation, debugging, testing, and documentation. Claude evaluated the application, recommended validation improvements, and provided a separate Netflix valuation challenge. Purdue GenAI Studio supplied integrated financial research and valuation challenges using `gpt-oss:120b`.

**Ownership and purpose.** I am responsible for the financial judgments and recommendations. BoilerPortfolio is an educational project and does not constitute investment advice.

## From valuing a company to making a portfolio decision

In corporate finance, I learned to estimate what a business is worth. In investment management, I learned to ask what happens to a portfolio when I add a position. Those questions belong in the same discussion. A company can generate substantial cash and still trade above a defensible estimate of value. Even at an attractive price, a purchase can add more downside than the portfolio can absorb. The asset sold to fund it matters, too.

I built BoilerPortfolio so an analyst, portfolio manager, or investment committee can follow that decision from the financial statements to the proposed trade. The **Executive Overview** presents the recommendation and binding constraints. **Company Analysis** shows the filing evidence and valuation assumptions, which feed the funded trade in **Portfolio Intelligence**. From there, **Risk & Scenarios** lets the analyst compare assumptions without altering the active case. **Market Research** offers a separate view of later historical price data. The **Research Copilot** helps challenge the reasoning, while **Data & Validation** lets a reviewer trace the inputs, tests, and decisions.

## The Netflix case

For my January 23, 2026 post-filing retrospective, I asked whether an illustrative **$5 million** portfolio should make a **$250,000** Netflix purchase funded by selling global equities. The historical reference close was **$86.12**. My standalone cash-flow model estimated **$50.05** per share in the base case and **$40.97–$59.17** across the low and high cases. Even the high estimate came in below the reference close. [Sources and assumptions](../data/sources-and-assumptions.md)

The portfolio question was what the proposed trade would add to losses if conditions deteriorated severely. The model used the severe-case Netflix valuation to estimate the stock’s repricing, then accounted for the equity exposure sold to fund the trade and two-sided fees. The proposed position added about **$183,600** in modeled stress loss against a **$100,000** budget. Both the valuation requirement and the portfolio limit failed. I recommended that the committee authorize no investment in Netflix under the modeled conditions. This was a decision under a dated set of assumptions. It makes no claim about today’s price or future returns. [Executed January results](../outputs/stage4-validation.md)

## Where AI helped, and where I intervened

The Research Copilot can propose a challenge to the valuation using approved filing disclosures and model results. BoilerPortfolio displays calculated figures separately so I can trace them to the relevant metric and source. The interpretation still needs review.

In one challenge, the Copilot suggested that faster content amortization could lift Netflix’s intrinsic value. I checked the annual report and found that Netflix already accelerates amortization. The timing of an accounting expense alone produces no additional cash. I corrected the interpretation and kept the valuation and investment recommendation unchanged. The automated checks had accepted the original response. That experience mattered more to me than a clean-looking answer. In a genuine Purdue benchmark, only **4 of 15** turns passed the strict checks, although all 15 preserved the active financial case. [My recorded correction](independent-ai-review.md) · [Validation and AI-use record](validation-and-ai-use.md)

## What testing changed about my own judgment

I reused my corporate valuation and investment management projects with Codex’s help. The source reconciliation matched the frozen filing inputs to SEC EDGAR, and later Alpha Vantage market history stayed outside the January decision. Codex ran the frozen suite, and **81 automated tests passed**, including checks of the valuation bridge, trade funding, and shared inputs. The scenario tools let me see which assumptions move the answer and which limits still bind. [Reuse and repair](reuse-and-repair.md) · [Financial validation](advanced-decision-validation.md)

Before the official changed-input test, I independently predicted a **$25** per-share increase from raising terminal growth from **3% to 5%** and committed that prediction before running it. Value rose **$10.80**, to **$60.85**. I had emphasized the narrower discount spread and underestimated the reinvestment needed to sustain faster growth. At the same terminal return on capital, the modeled reinvestment share rose from **20% to 33.3%**. I got the direction and investment decision right, but the size of the change was worth investigating. [Locked prediction](locked-changed-input.json) · [Executed result](locked-changed-input-result.json)

## Explore BoilerPortfolio

The public demo presents the frozen financial analysis. Live AI and private market research require authorized API access. Netflix is the implemented company case. An independent classmate successfully installed, tested, and launched the application in approximately four minutes. Based on her feedback, I added instructions for opening the terminal to make the setup more accessible. Improving live AI reliability, expanding company coverage, and developing forward-looking portfolio risk and return estimates are future priorities. For now, I recommend revision before formal approval, with supervised research and scenario analysis permitted. The committee retains both decisions.

[Independent cold-run record](https://github.com/alinam06/FIN439-Capstone/blob/main/docs/cold-run-record.md)

[Open the Streamlit demo](https://boilerportfolio-capstone.streamlit.app/) · [Explore the GitHub repository](https://github.com/alinam06/FIN439-Capstone)
