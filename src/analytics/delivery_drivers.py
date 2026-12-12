"""Late-delivery driver analysis: which kinds of orders arrive late, and how much it matters.

This is descriptive analysis. For each driver (distance, promised
window, seller volume, region, month...) we compare late rates across bands, test whether
the difference is real (chi-square + Cramer's V for size of effect), and measure how strongly
each numeric driver moves with delivery time (Spearman correlation).

Outputs
    reports/delivery_drivers.json          every test and band table
    data/processed/late_rate_by_*.csv      one table per driver (feeds the dashboards)
    mart.agg_route_performance             seller state -> customer state lanes with KPIs
"""
import json

import numpy as np
import pandas as pd
from scipy import stats

from src.config import PROCESSED_DIR, REPORTS_DIR
from src.db import engine, pipeline_step, query

ORDERS_SQL = """
SELECT d.order_id, d.seller_id, d.seller_state, d.customer_state, d.customer_region,
       d.purchase_ts, d.delivery_days, d.promised_days, d.distance_km, d.is_late,
       (d.seller_state = d.customer_state) AS same_state,
       f.items_value, f.freight_value, f.n_items, p.category, p.weight_g
FROM mart.fact_deliveries d
JOIN mart.fact_orders f USING (order_id)
LEFT JOIN mart.dim_product p ON p.product_id = f.main_product_id
"""

DISTANCE_BANDS = [0, 100, 500, 1000, 2000, np.inf]
DISTANCE_LABELS = ["<100 km", "100-500 km", "500-1,000 km", "1,000-2,000 km", "2,000+ km"]
PROMISE_BANDS = [0, 10, 20, 30, 40, np.inf]
PROMISE_LABELS = ["<10 days", "10-20 days", "20-30 days", "30-40 days", "40+ days"]
WEIGHT_BANDS = [-1, 500, 2000, 10000, np.inf]
WEIGHT_LABELS = ["<0.5 kg", "0.5-2 kg", "2-10 kg", "10+ kg"]


def load_orders():
    df = query(ORDERS_SQL)
    df["purchase_ts"] = pd.to_datetime(df["purchase_ts"])
    for c in ("delivery_days", "promised_days", "distance_km", "items_value", "freight_value", "weight_g"):
        df[c] = df[c].astype(float)
    df["is_late"] = df["is_late"].astype(bool)
    df["distance_band"] = pd.cut(df.distance_km, DISTANCE_BANDS, labels=DISTANCE_LABELS, right=False)
    df["promise_band"] = pd.cut(df.promised_days, PROMISE_BANDS, labels=PROMISE_LABELS, right=False)
    df["weight_band"] = pd.cut(df.weight_g, WEIGHT_BANDS, labels=WEIGHT_LABELS)
    df["purchase_month"] = df.purchase_ts.dt.to_period("M").astype(str)
    # 2016 and Sep 2018 have only a handful of delivered orders; keep months with full data
    df.loc[~df.purchase_month.between("2017-01", "2018-08"), "purchase_month"] = None
    df["freight_ratio"] = df.freight_value / df.items_value.replace(0, np.nan)
    # seller size = number of delivered orders over the whole period
    vol = df.groupby("seller_id").order_id.transform("count")
    df["seller_volume_band"] = pd.cut(vol, [0, 30, 100, 500, np.inf],
                                      labels=["<30 orders", "30-100", "100-500", "500+"])
    df["same_state"] = df.same_state.map({True: "Same state", False: "Different state"})
    return df


def band_table(df, col):
    t = (df.dropna(subset=[col]).groupby(col, observed=True)
         .agg(deliveries=("order_id", "count"), late=("is_late", "sum"),
              avg_delivery_days=("delivery_days", "mean")).reset_index())
    t["late_rate"] = t.late / t.deliveries
    t["share_of_all_late"] = t.late / t.late.sum()
    return t


def chi_square(df, col):
    d = df.dropna(subset=[col])
    table = pd.crosstab(d[col], d.is_late)
    chi2, p, dof, _ = stats.chi2_contingency(table)
    v = float(np.sqrt(chi2 / (table.values.sum() * (min(table.shape) - 1))))
    return {"chi2": float(chi2), "p_value": float(p), "dof": int(dof), "cramers_v": v}


def correlations(df):
    """Spearman correlation of each numeric driver with delivery time and with lateness."""
    out = {}
    for c in ("distance_km", "promised_days", "freight_ratio", "weight_g", "n_items", "items_value"):
        d = df[[c, "delivery_days", "is_late"]].dropna()
        r_days = stats.spearmanr(d[c], d.delivery_days)
        r_late = stats.spearmanr(d[c], d.is_late.astype(int))
        out[c] = {"spearman_vs_delivery_days": float(r_days.statistic),
                  "spearman_vs_late": float(r_late.statistic), "n": int(len(d))}
    return out


def seller_concentration(df, min_orders=30):
    """Pareto view: how much of the lateness sits with a small group of sellers?"""
    s = df.groupby("seller_id").agg(n=("order_id", "count"), late=("is_late", "sum"))
    s = s[s.n >= min_orders].copy()
    s["rate"] = s.late / s.n
    s = s.sort_values("rate", ascending=False)
    top = s.head(int(np.ceil(0.10 * len(s))))
    return {"sellers_considered": int(len(s)), "min_orders": min_orders,
            "worst_10pct_sellers": int(len(top)),
            "their_share_of_orders": float(top.n.sum() / s.n.sum()),
            "their_share_of_late": float(top.late.sum() / s.late.sum()),
            "their_late_rate": float(top.late.sum() / top.n.sum()),
            "everyone_else_late_rate": float(s.drop(top.index).late.sum() / s.drop(top.index).n.sum())}


def route_performance(df, min_orders=100):
    r = (df.dropna(subset=["seller_state"]).groupby(["seller_state", "customer_state", "customer_region"])
         .agg(deliveries=("order_id", "count"), late_rate=("is_late", "mean"),
              avg_delivery_days=("delivery_days", "mean"), avg_promised_days=("promised_days", "mean"),
              avg_distance_km=("distance_km", "mean"), freight_to_value=("freight_ratio", "median"))
         .reset_index())
    r = r[r.deliveries >= min_orders].sort_values("late_rate", ascending=False)
    r.round(4).to_sql("agg_route_performance", engine(), schema="mart", if_exists="replace", index=False)
    r.round(4).to_csv(PROCESSED_DIR / "route_performance.csv", index=False)
    return r


def run():
    with pipeline_step("delivery_drivers") as info:
        df = load_orders()
        drivers = {"distance_band": "Seller-to-customer distance", "promise_band": "Promised delivery window",
                   "same_state": "Same state vs different state", "seller_volume_band": "Seller size",
                   "customer_region": "Customer region", "weight_band": "Product weight",
                   "purchase_month": "Purchase month"}
        out = {"orders": int(len(df)), "overall_late_rate": float(df.is_late.mean()), "drivers": {}}
        for col, label in drivers.items():
            t = band_table(df, col)
            t.round(4).to_csv(PROCESSED_DIR / f"late_rate_by_{col}.csv", index=False)
            out["drivers"][col] = {"label": label, **chi_square(df, col),
                                   "bands": t.round(4).to_dict(orient="records")}
        dist = out["drivers"]["distance_band"]["bands"]
        out["distance_late_ratio_far_vs_near"] = dist[-1]["late_rate"] / dist[0]["late_rate"]
        out["correlations"] = correlations(df)
        out["seller_concentration"] = seller_concentration(df)
        routes = route_performance(df)
        out["routes_100plus_orders"] = int(len(routes))
        # rank drivers by effect size so the report leads with what matters most
        out["drivers_ranked_by_effect"] = sorted(out["drivers"], key=lambda c: -out["drivers"][c]["cramers_v"])
        (REPORTS_DIR / "delivery_drivers.json").write_text(json.dumps(out, indent=2, default=str))
        info["rows"] = len(df)
        sc = out["seller_concentration"]
        print(f"  far orders late {out['distance_late_ratio_far_vs_near']:.1f}x as often as near; "
              f"worst 10% of sellers = {sc['their_share_of_orders']:.0%} of orders, {sc['their_share_of_late']:.0%} of late")
    return out


if __name__ == "__main__":
    run()
