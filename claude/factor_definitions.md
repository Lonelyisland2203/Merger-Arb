# Factor Definitions

| # | Factor | Code | Weight cap | What to research | Source priority |
|---:|---|---|---:|---|---|
| 1 | Regulatory primary | `reg_primary` | 2.0 | Status of FTC/DOJ HSR, EC Phase I/II, SAMR, CFIUS. Second request issued? Statement of objections? Suit to block? Consent decree negotiations? | EDGAR DEFM14A; agency press; sector regulator filings |
| 2 | Regulatory secondary | `reg_secondary` | 1.0 | Sector regulator (FERC, FCC, FDA, banking). State AGs. Foreign secondary jurisdictions. | Same |
| 3 | Hostility / board | `hostility` | 1.5 | Unanimous board recommendation? Activist opposition? Topping bid rumors? Go-shop expired? | DEFM14A, 8-K, 13D filings |
| 4 | Shareholder vote | `shareholder` | 1.5 | Vote scheduled? Margin if held? ISS/Glass Lewis recommendations? Major holders public? | Proxy advisor reports; 13F |
| 5 | Financing | `financing` | 1.5 | Debt commitments dated and active? Acquirer cash on hand? Credit market conditions? Bridge facility status? | EDGAR exhibits; FRED for HY OAS |
| 6 | Litigation material | `litigation` | 1.0 | Material lawsuit, third-party consents, IP, labor, or JV partner challenges. Routine shareholder disclosure suits are not material. | Court dockets; 8-K; news |
| 7 | MAC clause risk | `mac` | 1.0 | Target business deterioration that could trigger MAC; carve-out language; event-driven precedent. | DEFM14A merger agreement |
| 8 | Timeline | `timeline` | 1.0 | Days since announcement vs benchmark. Outside date approaching? Extended once? | Calculate from announcement date |
| 9 | Strategic rationale | `strategic` | 1.0 | Acquirer stock move, sector deterioration, buyer's remorse signals, target fundamentals. | Earnings releases; CEO commentary |
| 10 | Options market signal | `options` | 1.5 | P_options divergence, target skew, acquirer put skew. | Bloomberg OVDV / Cboe |
| 11 | Arbitrageur positioning | `arb_positioning` | 1.0 | 13F arb fund ownership, borrow trajectory, crowding, days-to-cover. | 13F via EDGAR; borrow data |
| 12 | Macro overlay | `macro` | 1.0 | HY OAS regime, USD strength, VIX regime, comparable close rates. | FRED, Cboe |
