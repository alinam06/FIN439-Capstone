# Failure budget

| Priority | Failure mode | Evidence and uncertainty | Decision impact | Decisive test | Response / owner |
|---|---|---|---|---|---|
| 1 | Wrong time or share/price basis | 10-K arrived after regular close. The basis check passed in the fixture. | Incorrect headroom and scenario marks | Reject mismatched timestamps, price and share basis | Block the packet. Analyst verifies source and cutoff. |
| 2 | Misstated funded downside or an unsupported risk claim | NAV reconciliation passed. Sleeve marks, liquidity, look-through and annual overlay risk remain assumptions or gaps. | Position risk could be understated | Independently reconcile proceeds, fees, and post-shock net NAV. Challenge the structural stress budget. | Block hard breaches and keep clearance at zero. Analyst owns inputs and committee owns limits. |
| 3 | Decision evidence fails to reproduce or review | Current calculations and application-script checks passed in the installed environment. The independent cold run and cross-system AI comparison remain open. The completed independent AI correction and limited live benchmark are documented. [Validation and AI-use record](validation-and-ai-use.md) | Committee cannot trace or rely on the output | README-only fresh install, visible-output tie-out and challenged AI response | Record first failure, repair or qualify, then retest. Reviewer and analyst. |

Cold-run evidence pending. Record commit, OS and interpreter, install and launch commands, elapsed time, first failure, response and visible-output location. Reconcile the visible output, evidence graph, memo, validation record and videos against the final submitted versions.

Stage 3 updated the second slot with a separate 2% incremental stress limit, and the third slot with guarded Purdue and manual intake, case-version invalidation, and analyst disposition. Automated checks cover these controls. The later independent AI correction documented a weakness that the automated checks missed. [Independent AI review](independent-ai-review.md) The three-slot allocation is retained.
