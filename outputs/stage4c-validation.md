# Stage 4C validation — December 5, 2026

## Genuine production interaction

The student used Purdue GenAI Studio with gpt-oss:120b through BoilerPortfolio. The exported Purdue turn at 22:19:17 UTC used the challenge-assumptions action and returned `evidence_ids = ["NETFLIX-CONTENT", "structural_pnl"]`. `NETFLIX-CONTENT` is a valid source. `structural_pnl` is a valid metric ID whose approved source is `PORTFOLIO`. The returned source list had no duplicates. The original generic rejection therefore combined a wrong identifier type with other possible errors.

The earlier exact prompt instructed the model to cite metric IDs separately, but the response example used a generic source placeholder and the allowed names were left inside the large packet. The revised prompt lists exact source IDs and metric-to-source mappings beside the schema. This improves instructions while preserving strict application validation.

An unchanged copy of the student export is in ignored local storage under `private/validation/purdue-20261205T221917Z.ai-review.json`. The original and copy had matching SHA-256 `8d005050d20c7c32b6f22e12ab040e6ead769bed699c0503483d7f8e8226d4ed`. The local replay identified the exact mismatch. The explicit, catalog-backed correction produced source IDs `NETFLIX-CONTENT` and `PORTFOLIO`, with `structural_pnl` in `fact_refs`. It passed all guards and remained pending human verification. The original response and prompt remained unchanged. No new API request or analyst disposition occurred.

## Safeguards and checks

- Known duplicate source or metric IDs can be safely collapsed and recorded. Unknown or malformed IDs, duplicate JSON keys, unsupported numbers and scenario violations remain blocked.
- The repair action is local and restricted to the placement of exact existing catalog IDs. It cannot invent sources or alter narrative, financial figures or requested adjustments. The corrected response is stored separately, and the financial guards rerun. Imported archived turns do not count as current live evidence or authorize scenario changes.
- All **47 tests passed**, including the prior 41. New coverage uses synthetic prose with the genuine identifier pattern, duplicate normalization, unknown source rejection, numeric guard persistence, archived-turn isolation, compact formatting and deterministic comparison interpretation.
- AppTest rendered all seven pages and both actual cached market windows. The January baseline remained **$50.05 per share** with **$183,613.40 incremental loss** against **$100,000** and **$83,613.40 over budget**. Clearance remained zero.
- Browser access host was unavailable and native Chrome timed out. Local browser checks at 1280 × 800 and 100% / 125% zoom remain required. The revised chart uses two independent fixed-height HTML tracks with exact percentages outside the tracks. Automated output validation does not establish visual correctness.
