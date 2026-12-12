"""Customer analytics: RFM segmentation and monthly cohort retention.

Olist gives every ORDER a new customer_id; the real person is customer_unique_id.
Using customer_id would make every customer look like a one-time buyer.
"""
import json

import matplotlib
import numpy as np
import pandas as pd

from src.config import FIGURES_DIR, REPORTS_DIR
from src.db import pipeline_step, query

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SNAPSHOT = pd.Timestamp("2018-09-01")


def rfm():
    df = query("""SELECT customer_unique_id, purchase_ts, paid_value FROM mart.fact_orders
                  WHERE order_status NOT IN ('canceled','unavailable') AND paid_value IS NOT NULL
                  AND purchase_ts < '2018-09-01'""")
    df["purchase_ts"] = pd.to_datetime(df["purchase_ts"])
    g = df.groupby("customer_unique_id").agg(
        recency_days=("purchase_ts", lambda s: (SNAPSHOT - s.max()).days),
        frequency=("purchase_ts", "count"), monetary=("paid_value", "sum"))
    g["monetary"] = g["monetary"].astype(float)
    # quintile scores (5 = best). Frequency is almost always 1, so it is scored 1 / 2 / 3+ directly.
    g["R"] = pd.qcut(g.recency_days.rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    g["F"] = np.select([g.frequency >= 3, g.frequency == 2], [5, 3], 1)
    g["M"] = pd.qcut(g.monetary.rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)

    def label(r):
        if r.F >= 3 and r.R >= 4:
            return "Loyal - recent repeat buyers"
        if r.F >= 3:
            return "Repeat buyers at risk"
        if r.R >= 4 and r.M >= 4:
            return "New high spenders"
        if r.R >= 4:
            return "New low spenders"
        if r.M >= 4:
            return "Lapsed high spenders"
        return "Lapsed low spenders"

    g["segment"] = g.apply(label, axis=1)
    seg = g.groupby("segment").agg(customers=("R", "size"), avg_recency=("recency_days", "mean"),
                                   avg_orders=("frequency", "mean"), revenue=("monetary", "sum"))
    seg["revenue_share"] = seg.revenue / seg.revenue.sum()
    seg["customer_share"] = seg.customers / seg.customers.sum()
    return g, seg.sort_values("revenue", ascending=False)


def cohorts():
    df = query("""SELECT customer_unique_id, purchase_ts FROM mart.fact_orders
                  WHERE order_status NOT IN ('canceled','unavailable') AND purchase_ts >= '2017-01-01'
                  AND purchase_ts < '2018-09-01'""")
    df["month"] = pd.to_datetime(df.purchase_ts).dt.to_period("M")
    first = df.groupby("customer_unique_id").month.min().rename("cohort")
    df = df.join(first, on="customer_unique_id")
    df["age"] = (df.month - df.cohort).apply(lambda x: x.n)
    size = df[df.age == 0].groupby("cohort").customer_unique_id.nunique()
    active = df.groupby(["cohort", "age"]).customer_unique_id.nunique().unstack(fill_value=0)
    retention = active.div(size, axis=0)
    return retention


def run():
    with pipeline_step("segmentation") as info:
        customers, seg = rfm()
        retention = cohorts()
        seg.to_csv(REPORTS_DIR / "rfm_segments.csv")
        retention.to_csv(REPORTS_DIR / "cohort_retention.csv")
        repeat_rate = float((customers.frequency > 1).mean())
        m1 = retention[1].dropna()
        m3 = retention[3].dropna() if 3 in retention else pd.Series(dtype=float)
        out = {"customers": int(len(customers)), "repeat_customer_rate": repeat_rate,
               "avg_month1_retention": float(m1.mean()), "avg_month3_retention": float(m3.mean()),
               "segments": seg.round(4).reset_index().to_dict(orient="records")}
        (REPORTS_DIR / "segmentation.json").write_text(json.dumps(out, indent=2, default=float))
        fig, ax = plt.subplots(figsize=(9, 5))
        show = retention.iloc[:, 1:13] * 100
        im = ax.imshow(show.values, cmap="Blues", aspect="auto")
        ax.set_yticks(range(len(show)), [str(c) for c in show.index]); ax.set_xticks(range(show.shape[1]), show.columns)
        ax.set_xlabel("months since first purchase"); ax.set_title("Cohort retention (% of cohort buying again)")
        fig.colorbar(im); fig.tight_layout(); fig.savefig(FIGURES_DIR / "cohort_retention.png", dpi=150); plt.close(fig)
        info["rows"] = len(customers)
        print(f"  {len(customers):,} customers, {repeat_rate:.1%} bought more than once")
    return out


if __name__ == "__main__":
    run()
