"""Demand trends and seasonality, reported the way a business review would read them.

Just what happened, compared like for like:
  - year-over-year growth for the months that exist in both years (Jan-Aug 2017 vs 2018)
  - month-over-month change and 3-month rolling averages (SQL window functions)
  - weekday pattern and the Black Friday 2017 spike vs the 4 weeks before it
  - growth by region, so planners see where demand is moving

Outputs: reports/trends.json, data/processed/monthly_kpis.csv, data/processed/region_growth.csv
"""
import json

import pandas as pd

from src.config import PROCESSED_DIR, REPORTS_DIR
from src.db import pipeline_step, query

MONTHLY_SQL = """
WITH m AS (
    SELECT DATE_TRUNC('month', purchase_ts)::date AS month,
           COUNT(*)                         AS orders,
           SUM(paid_value)                  AS revenue,
           COUNT(DISTINCT customer_unique_id) AS customers
    FROM mart.fact_orders
    WHERE order_status NOT IN ('canceled', 'unavailable')
      AND purchase_ts >= '2017-01-01' AND purchase_ts < '2018-09-01'
    GROUP BY 1
)
SELECT month, orders, ROUND(revenue, 2) AS revenue, customers,
       ROUND(revenue / orders, 2)                                                    AS avg_order_value,
       ROUND(100.0 * (orders - LAG(orders) OVER w) / NULLIF(LAG(orders) OVER w, 0), 1) AS mom_orders_pct,
       ROUND(100.0 * (orders - LAG(orders, 12) OVER w) / NULLIF(LAG(orders, 12) OVER w, 0), 1) AS yoy_orders_pct,
       ROUND(AVG(orders) OVER (w ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 0)        AS orders_3m_avg
FROM m WINDOW w AS (ORDER BY month)
ORDER BY month
"""

REGION_SQL = """
SELECT customer_region AS region,
       COUNT(*) FILTER (WHERE purchase_ts >= '2017-01-01' AND purchase_ts < '2017-09-01') AS orders_jan_aug_2017,
       COUNT(*) FILTER (WHERE purchase_ts >= '2018-01-01' AND purchase_ts < '2018-09-01') AS orders_jan_aug_2018
FROM mart.fact_orders
WHERE order_status NOT IN ('canceled', 'unavailable') AND customer_region IS NOT NULL
GROUP BY 1
"""

WEEKLY_SQL = """
SELECT DATE_TRUNC('week', purchase_ts)::date AS week_start, COUNT(*) AS orders
FROM mart.fact_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
  AND purchase_ts >= '2017-01-02' AND purchase_ts < '2018-08-27'
GROUP BY 1 ORDER BY 1
"""

WEEKDAY_SQL = """
SELECT EXTRACT(isodow FROM purchase_ts)::int AS weekday, COUNT(*) AS orders
FROM mart.fact_orders
WHERE order_status NOT IN ('canceled', 'unavailable') AND purchase_ts >= '2017-01-01' AND purchase_ts < '2018-09-01'
GROUP BY 1 ORDER BY 1
"""


def run():
    with pipeline_step("trends") as info:
        monthly = query(MONTHLY_SQL)
        monthly.to_csv(PROCESSED_DIR / "monthly_kpis.csv", index=False)

        # like-for-like year-over-year: Jan-Aug in both years
        monthly["month"] = pd.to_datetime(monthly["month"])
        m = monthly.set_index("month")
        y17 = m.loc["2017-01":"2017-08"]
        y18 = m.loc["2018-01":"2018-08"]
        yoy_orders = y18.orders.sum() / y17.orders.sum() - 1
        yoy_revenue = float(y18.revenue.sum()) / float(y17.revenue.sum()) - 1

        regions = query(REGION_SQL)
        regions["growth_pct"] = (100 * (regions.orders_jan_aug_2018 / regions.orders_jan_aug_2017 - 1)).round(1)
        regions = regions.sort_values("growth_pct", ascending=False)
        regions.to_csv(PROCESSED_DIR / "region_growth.csv", index=False)

        weekly = query(WEEKLY_SQL)
        weekly["week_start"] = pd.to_datetime(weekly["week_start"])
        bf = weekly[weekly.week_start == "2017-11-20"].orders.iloc[0]   # week containing 24 Nov 2017
        before = weekly[(weekly.week_start >= "2017-10-23") & (weekly.week_start < "2017-11-20")].orders.mean()

        wd = query(WEEKDAY_SQL)
        wd["share"] = wd.orders / wd.orders.sum()
        names = {1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", 7: "Sun"}

        out = {
            "yoy_jan_aug": {"orders_2017": int(y17.orders.sum()), "orders_2018": int(y18.orders.sum()),
                            "orders_growth_pct": round(100 * yoy_orders, 1),
                            "revenue_growth_pct": round(100 * yoy_revenue, 1),
                            "aov_2017": round(float(y17.revenue.sum()) / y17.orders.sum(), 2),
                            "aov_2018": round(float(y18.revenue.sum()) / y18.orders.sum(), 2)},
            "black_friday_2017": {"week_orders": int(bf), "avg_previous_4_weeks": round(float(before), 0),
                                  "uplift_pct": round(100 * (bf / before - 1), 1)},
            "weekday_share": {names[r.weekday]: round(r.share, 4) for r in wd.itertuples()},
            "region_growth_pct": regions.set_index("region").growth_pct.to_dict(),
            "peak_month": m.orders.idxmax().strftime("%Y-%m"),
        }
        (REPORTS_DIR / "trends.json").write_text(json.dumps(out, indent=2, default=float))
        info["rows"] = len(monthly)
        print(f"  orders Jan-Aug 2018 vs 2017: {out['yoy_jan_aug']['orders_growth_pct']:+.1f}%; "
              f"Black Friday week {out['black_friday_2017']['uplift_pct']:+.0f}% vs prior 4 weeks")
    return out


if __name__ == "__main__":
    run()
