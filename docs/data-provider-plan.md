# Financial data provider plan

Keep the January historical case frozen. Any future current-data case needs its own cutoff, source versions, and review. No market-data connectors run in Stage 3.

| Need | Candidate and access | Timing, licensing and reproducibility |
|---|---|---|
| Company filings and financial facts | SEC EDGAR public submissions and Company Facts, plus original filings and issuer releases. Public read APIs require no key. Use SEC fair-access request identification and rate controls. | Resolve CIK, filing accession, acceptance timestamp, period, units and amendment lineage. Prefer the filed document when extensions, segment detail or disclosure text matter. Archive permissible evidence and verify availability at the case cutoff. |
| Historical security prices | Alpha Vantage documented price series with provider key and endpoint-specific entitlement, or an institutionally licensed exchange-data vendor. | For valuation use the regular-session close and maintain the share basis. For return research record total-return adjustment, corporate actions, exchange timezone and vintage. Alpha Vantage personal access does not imply commercial display or redistribution rights. Obtain applicable permissions before caching or exporting data. |
| ETF holdings and instrument detail | Issuer holdings disclosures, prospectuses and dated factsheets. Alpha Vantage ETF Profile & Holdings is a candidate with account entitlements. SEC fund filings can supplement where relevant. | Confirm effective date versus release date, completeness and share class. A current holdings list cannot prove historical look-through. Verify approved reuse, cash eligibility and redemption evidence separately. |
| Macro and rates | FRED API with registered key. Use ALFRED real-time periods for supported historical vintages, or original Treasury and statistical-agency releases. | Record series ID, observation date, release timestamp if needed, units, vintage and retrieval time. Some underlying series have third-party rights. For intraday boundaries verify the primary release time. |

Provider docs: [SEC EDGAR read APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), [Alpha Vantage endpoints](https://www.alphavantage.co/documentation/), [Alpha Vantage terms](https://www.alphavantage.co/terms_of_service/), [FRED and ALFRED vintages](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html).

Start future integration with an authorized SEC filing adapter and a reviewed, permissioned price fixture. Record vendor, dataset, as-of timestamp, transformation, raw hash and applicable license before adding any new evidence to the decision packet or sharing it with an AI provider.
