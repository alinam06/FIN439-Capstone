# Interface audit

| Interface | Expected contract | Actual Stage 2 behavior | Failure consequence | Repair or qualification |
|---|---|---|---|---|
| Identity and basis | NFLX common equity, USD per post-split share | Ticker and ISIN, currency, share and price basis validated | Wrong issuer or 10× mispricing | Reject mismatches before model evaluation |
| Time and availability | Close at 16:00 ET, post-filing retrospective at 16:06:33 ET | Separate offset-aware timestamps. Observations and availability recorded in ledger. | Look-ahead claim or mixed data | Fixed historical pair. November inputs excluded. |
| Valuation scenarios | Four named scenarios, positive reference price, finite and nonnegative USD/share values | Exact scenario order and cash bridge checked. Source/model versions and calculation status required. | Stale or mixed scenario alters eligibility and stress | Unsupported versions or failed checks raise a visible error |
| Frequency and signs | Instantaneous repricing for the funded overlay, annual decimals for classroom return and risk | Positive P&L means gain. Costs lower NAV and are funded by the sale. | DCF gap misreported as expected return or trading fee omitted | Independent P&L validation and separate display |
| Weights and approvals | Fully funded long-only reference and post-cost candidate | Weight sum and funding sufficiency enforced. Modeled and cleared weights shown separately. | Unfunded or unauthorized position | Valuation, policy and evidence screens. Analyst owns assumptions and committee owns clearance. |

Executed shared-input checks reject a wrong share basis and a ten-times close, and reject mismatched identity, timestamps, versions and calculation status. The app-script check verified that an invalid funding request removes the previous result. The synthetic propagation test checks the valuation-to-P&L link on a controlled test fixture. This checkpoint preceded the designated experiment and the live AI review. I later committed the AI-off prediction before executing the designated test. [Locked prediction](locked-changed-input.json) · [Executed result](locked-changed-input-result.json)

## Stage 3 interface additions

| Interface | Expected contract | Actual behavior | Failure consequence | Repair or qualification |
|---|---|---|---|---|
| Financial case to GenAI | Only dated public evidence, classifications, active forecast, portfolio constraints and outputs | Canonical evidence hash binds model reply to current material inputs | Stale finding falsely supports approval | Recompute hash on changes and retain prior reports as historical review |
| Response to analyst | Exact fields, known evidence IDs, finite bounded scenario and matching case | Same validator for API and manual routes. Narrative figures and scripted action directives rejected. | Fabricated number, bogus reference or compromised claim | Reject structural failures and require independent human verification even for valid schema. Guard cannot infer truth or detect every misleading paraphrase. |
| Analyst to financial engine | Current valid scenario, accepted and verified, then explicitly executed | Only approved structural WACC uplift or forecast revenue-growth reduction runs | Unreviewed model or portfolio change | Check action, source verification, selected policy and limits. Preserve the original text and record scenario outcome. |
| Review to system use | Open current or inherited issue blocks completed review | Manual or Purdue record with factual review required; approval remains unsaved human judgment | False readiness | Fresh case review after financial adjustment. Treat any valid unresolved finding as material pending disposition. |

Mocked Purdue transport and synthetic manual workflow checks are executed. Those checks used fixtures. I later reviewed a genuine Purdue valuation challenge against the filing and recorded my correction separately. [Independent AI review](independent-ai-review.md)
