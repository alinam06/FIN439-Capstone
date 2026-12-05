# Stage 4 executed validation — December 5, 2026

## Frozen January baseline

The default historical analysis is as of the January 23, 2026 post-filing cutoff, with the earlier $86.12 regular close as the reference. The base FCFF value is $50.0452270609 per share, or $50.05 displayed. Base valuation headroom is −41.89%. On starting NAV of $5 million, structural stress P&L is −$300,000 for the reference and −$483,613.40 for the funded proposal, a **−$183,613.40** increment against a $100,000 illustrative budget. The valuation hurdle and incremental stress budget both block modeled eligibility. Implementation clearance and live authorization are zero.

## Historical research

Executed on private Alpha Vantage caches, without new provider requests. The later-vintage 36-return window uses 37 aligned price dates from November 30, 2023 through November 30, 2026. The 60-return window uses 61 aligned dates from November 30, 2021 through November 30, 2026. Risk matrices and funded paths calculated with the real cached closes. Neither the price paths nor derived licensed results are checked into Git. The later data do not feed the frozen January decision or Purdue evidence.

Asset returns use close-to-close adjusted price ratios. Sample covariance and volatility are annualized from monthly observations. Historical portfolios begin at $10,000. The reference starts with 60% VT and 40% LQD, and the funded hypothetical overlay pays entry costs. Both paths rebalance annually before January returns, drift between rebalances, and pay the modeled turnover cost and monthly fee drag. No terminal liquidation charge is included. The retrospective allocation is illustrative and lacks out-of-sample validation.

## Executed and pending checks

- 34 automated tests passed with CPython 3.14.7 and Streamlit 1.67.0 in the installed environment. All prior 25 test cases were retained. App test selectors now use the sidebar, and invalid input is checked against the preserved active case.
- New tests cover consecutive windows, cutoffs, duplicate/missing/mismatched observations, sample annualization, drift, funding and fees, annual rebalancing, case restoration, input propagation, offline availability, confirmed reset and failed refresh preservation.
- Streamlit AppTest exercised all seven sections, including Market Research with the real private cache. The default result and credential-free and missing-data states were also exercised. Stage 3B recorded successful live provider responses reported by the student. Stage 4 did not repeat those provider calls.
- Browser visual QA and an independent README-only cold run remain open. The local sandbox denied a new Streamlit socket bind, and macOS Computer Use permission was unavailable for the existing browser. See the README walkthrough.
- The genuine case-specific Purdue response and student disposition, final committee decisions, and official Locked Changed-Input experiment remain pending.

## Dark-terminal acceptance pass

All 34 tests passed again after applying the dark theme. AppTest checked every page, default zero authorization, and both real-cache chart windows. Chart specifications use the same navy analytical surface as the controls. Selected color pairs measured 17.64:1 for primary text on the canvas, 6.10:1 for secondary text on a card, and 12.66:1 for the teal navigation accent on the sidebar. These checks validate the supplied colors and rendered app structure. Layout, fit, chart interactivity and scrolling at laptop viewport sizes still require the visual walkthrough in the README.
