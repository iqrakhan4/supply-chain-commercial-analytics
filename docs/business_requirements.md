# Business requirements

## Users and decisions
| User | Decision | What SupplySense gives them |
|---|---|---|
| Operations lead | Where should we fix delivery first? | Late rate by distance, route, region and seller, ranked by effect size |
| Logistics planner | When and where does demand rise? | Monthly and weekly trends, YoY growth by region, Black Friday uplift |
| Category / seller manager | Which sellers and categories cause problems? | Seller scorecard, category freight burden and reviews |
| Finance | What does shipping cost us per region? | Freight-to-value by region and weight band |
| Marketing | Which channels bring sellers who actually sell? | Lead → deal → active-seller funnel by channel |

## Questions in scope
1. Which kinds of orders arrive late, and how much does each factor matter?
2. How fast is demand growing, and when are the peaks?
3. Which sellers, states, routes and categories underperform on delivery and reviews?
4. How heavy is freight cost by region and product weight?
5. Which customer and seller segments contribute the most value?

## Success measures
* Every warehouse data quality check passes on each run
* Every driver is reported with a test and an effect size, not only a p-value
* Growth is compared like for like (same months in both years)
* Dashboard numbers reconcile to `reports/results_summary.json`

## Out of scope
Real carrier contracts and warehouse capacities (not in the data), real-time alerts, causal claims from observational data.
