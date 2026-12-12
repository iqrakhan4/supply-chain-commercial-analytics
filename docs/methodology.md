# Methodology

## 1. Delivery driver analysis (`src/analytics/delivery_drivers.py`)
* **Outcome:** delivered after the promised date (`is_late`). 96,470 delivered orders, 6.8% late.
* **Bands:** each order is placed in a band for every driver: distance (haversine, seller → customer), promised window,
  same state vs different state, seller size, customer region, product weight and purchase month (Jan 2017 – Aug 2018 only;
  2016 and Sep 2018 have too few delivered orders).
* **For each driver:** late rate and share of all late deliveries per band, a chi-square test of independence, and
  **Cramér's V** as the size of the effect (0.1 small, 0.3 medium). With ~100K orders almost every p-value is tiny,
  so drivers are ranked by Cramér's V, not by p-value.
* **Correlation:** Spearman correlation of each numeric driver with delivery days (distance: 0.54) and with lateness.
* **Concentration (Pareto):** sellers with 30+ deliveries ranked by late rate; the worst 10% (63 sellers) hold 6.1% of orders and 15.0% of late deliveries.
* **Routes:** seller state → customer state lanes with 100+ deliveries are written to `mart.agg_route_performance` for the dashboards.

| Driver | Cramér's V | Worst band | Best band |
|---|---|---|---|
| Purchase month | 0.193 | Mar 2018: 19.0% late | several 2017/2018 months: 1–4% |
| Customer region | 0.077 | Northeast 12.7% | South 5.9% |
| Distance | 0.075 | 2,000+ km 12.0% | <100 km 4.5% |
| Same vs different state | 0.068 | Different state 8.1% | Same state 4.5% |
| Promised window | 0.059 | <10 days 10.5% | 40+ days 2.3% |

## 2. Trends and seasonality (`src/analytics/trends.py`)
* Monthly orders, revenue, customers and average order value with **LAG** (month-over-month, year-over-year) and a
  3-month rolling average, all in SQL window functions.
* **Like-for-like growth:** Jan–Aug 2018 vs Jan–Aug 2017 only, the months that exist in both years: orders +137.3%, revenue +140.3%.
* **Black Friday 2017:** the week of 20 Nov had 2,973 orders vs an average of 1,088 in the four weeks before (+173%).
* Weekday share of orders (Mon 16.3% → Sat 11.0%) and growth by region.

## 3. Freight cost
`sql/analytical_queries/07_freight_cost_by_region_weight.sql`: freight per order and freight-to-value by customer region and weight band.
Kruskal-Wallis test + ε² on freight share by region (median 36% North vs 21% Southeast).

## 4. Statistics (`src/analytics/statistics.py`)
* **Late vs reviews:** Mann-Whitney U, bootstrap 95% CI of the mean difference, Cliff's delta.
* **Bad review odds:** 2x2 table (late / on time × 1–2 stars / 3–5 stars), odds ratio 16.0 with a 95% CI by Woolf's method (15.2–17.0).
* **Channel conversion:** χ² + Cramér's V, exact (Clopper-Pearson) binomial CIs per channel.
* **Simulated A/B test:** priority handling for 2,000+ km orders. Base late rate is the observed 12.0%; the 25% reduction is an
  **assumption**. The sample size for 80% power at α = 0.05 is 1,636 orders per group, and the simulated result is read with a
  χ² test and a CI of the difference. It shows test design only — it is not a result.

## 5. Customers
RFM on `customer_unique_id`, recency at 2018-09-01. Monthly cohorts: average month-1 retention 0.5%.
