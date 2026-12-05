# Interface audit

| Interface | Expected contract | Actual Stage 2 behavior | Failure consequence | Repair or qualification |
|---|---|---|---|---|
| Identity and basis | NFLX common equity, USD per post-split share | Ticker and ISIN, currency, share and price basis validated | Wrong issuer or 10× mispricing | Reject mismatches before model evaluation |
| Time and availability | Close at 16:00 ET, post-filing retrospective at 16:06:33 ET | Separate offset-aware timestamps. Observations and availability recorded in ledger. | Look-ahead claim or mixed data | Fixed historical pair. November inputs excluded. |
| Valuation scenarios | Four named scenarios, positive reference price, finite and nonnegative USD/share values | Exact scenario order and cash bridge checked. Source/model versions and calculation status required. | Stale or mixed scenario alters eligibility and stress | Unsupported versions or failed checks raise a visible error |
| Frequency and signs | Instantaneous repricing for the funded overlay, annual decimals for classroom return and risk | Positive P&L means gain. Costs lower NAV and are funded by the sale. | DCF gap misreported as expected return or trading fee omitted | Independent P&L validation and separate display |
| Weights and approvals | Fully funded long-only reference and post-cost candidate | Weight sum and funding sufficiency enforced. Modeled and cleared weights shown separately. | Unfunded or unauthorized position | Valuation, policy and evidence screens. Analyst owns assumptions and committee owns clearance. |

Executed shared-input checks reject a wrong share basis and a ten-times close, and reject mismatched identity, timestamps, versions and calculation status. The app-script check verified that an invalid funding request removes the previous result. The synthetic propagation test checks the valuation-to-P&L link on a controlled test fixture. The designated experiment still requires the student's pre-run GitHub lock. A GenAI contradiction probe, independent verification, and a disposition for studio evidence remain pending.
