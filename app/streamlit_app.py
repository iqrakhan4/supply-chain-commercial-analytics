"""SupplySense decision-support app.

    streamlit run app/streamlit_app.py

Pages: Operations overview | Delivery drivers | Trends & seasonality | Freight & routes | Customers & sellers
Reads from PostgreSQL (mart schema) and the files in reports/ written by run_pipeline.py.
"""
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.config import PROCESSED_DIR, REPORTS_DIR  # noqa: E402
from src.db import query  # noqa: E402

st.set_page_config(page_title="SupplySense", layout="wide")


@st.cache_data
def sql(q):
    return query(q)


@st.cache_data
def report(name):
    return json.loads((REPORTS_DIR / name).read_text())


page = st.sidebar.radio("Page", ["Operations overview", "Delivery drivers", "Trends & seasonality",
                                 "Freight & routes", "Customers & sellers"])
st.sidebar.caption("Data: Olist Brazilian e-commerce, 2016-2018.")

if page == "Operations overview":
    st.title("Operations overview")
    k = sql("""SELECT COUNT(*) orders, SUM(paid_value) revenue,
                      AVG(CASE WHEN order_status='canceled' THEN 1 ELSE 0 END) cancel_rate FROM mart.fact_orders""").iloc[0]
    d = sql("SELECT AVG((NOT is_late)::int) on_time, AVG(delivery_days) days FROM mart.fact_deliveries").iloc[0]
    c = st.columns(4)
    c[0].metric("Orders", f"{k.orders:,.0f}")
    c[1].metric("Revenue (BRL)", f"{k.revenue/1e6:,.2f}M")
    c[2].metric("On-time delivery", f"{d.on_time:.1%}")
    c[3].metric("Avg delivery days", f"{d.days:.1f}")
    monthly = pd.read_csv(PROCESSED_DIR / "delivery_kpis_by_month.csv", parse_dates=["month"]).set_index("month")
    st.subheader("On-time rate by purchase month")
    st.line_chart(monthly[["on_time_rate", "on_time_rate_3m_rolling"]])
    st.subheader("Slowest customer states")
    st.dataframe(pd.read_csv(PROCESSED_DIR / "regional_bottlenecks.csv").head(10), hide_index=True)

elif page == "Delivery drivers":
    st.title("What makes deliveries late")
    dd = report("delivery_drivers.json")
    sc = dd["seller_concentration"]
    dist = dd["drivers"]["distance_band"]["bands"]
    c = st.columns(4)
    c[0].metric("Late rate (all delivered)", f"{dd['overall_late_rate']:.1%}")
    c[1].metric("Late rate, 2,000+ km", f"{dist[-1]['late_rate']:.1%}", f"{dd['distance_late_ratio_far_vs_near']:.1f}x vs <100 km",
                delta_color="inverse")
    c[2].metric("Worst 10% of sellers: share of orders", f"{sc['their_share_of_orders']:.1%}")
    c[3].metric("...and share of late deliveries", f"{sc['their_share_of_late']:.1%}")
    labels = {k: v["label"] for k, v in dd["drivers"].items()}
    col = st.selectbox("Driver", list(labels), format_func=labels.get)
    t = pd.DataFrame(dd["drivers"][col]["bands"]).set_index(col)
    st.bar_chart(t["late_rate"], sort=False)
    st.dataframe(t.style.format({"late_rate": "{:.1%}", "share_of_all_late": "{:.1%}", "avg_delivery_days": "{:.1f}"}))
    st.caption(f"Chi-square p = {dd['drivers'][col]['p_value']:.2g}, Cramer's V = {dd['drivers'][col]['cramers_v']:.3f} "
               "(effect size: 0.1 small, 0.3 medium).")
    st.subheader("Effect size by driver")
    st.dataframe(pd.DataFrame([{"driver": labels[k], "cramers_v": dd["drivers"][k]["cramers_v"]}
                               for k in dd["drivers_ranked_by_effect"]]).round(3), hide_index=True)
    st.subheader("Correlation with delivery time (Spearman)")
    st.dataframe(pd.DataFrame(dd["correlations"]).T.round(3))

elif page == "Trends & seasonality":
    st.title("Demand trends and seasonality")
    tr = report("trends.json")
    y = tr["yoy_jan_aug"]
    c = st.columns(4)
    c[0].metric("Orders Jan-Aug 2018", f"{y['orders_2018']:,}", f"{y['orders_growth_pct']:+.1f}% YoY")
    c[1].metric("Revenue growth YoY", f"{y['revenue_growth_pct']:+.1f}%")
    c[2].metric("Avg order value 2018 (BRL)", f"{y['aov_2018']:.0f}", f"{y['aov_2018'] - y['aov_2017']:+.1f} vs 2017")
    c[3].metric("Black Friday 2017 week", f"{tr['black_friday_2017']['uplift_pct']:+.0f}%", "vs previous 4 weeks")
    m = pd.read_csv(PROCESSED_DIR / "monthly_kpis.csv", parse_dates=["month"]).set_index("month")
    st.subheader("Monthly orders with 3-month rolling average")
    st.line_chart(m[["orders", "orders_3m_avg"]])
    st.dataframe(m.reset_index().assign(month=lambda d: d.month.dt.strftime("%Y-%m")), hide_index=True)
    c = st.columns(2)
    c[0].subheader("Growth by region (Jan-Aug, 2018 vs 2017)")
    c[0].dataframe(pd.read_csv(PROCESSED_DIR / "region_growth.csv"), hide_index=True)
    c[1].subheader("Share of orders by weekday")
    c[1].bar_chart(pd.Series(tr["weekday_share"]), sort=False)

elif page == "Freight & routes":
    st.title("Freight cost and route performance")
    fr = pd.read_csv(PROCESSED_DIR / "freight_cost_by_region_weight.csv")
    region = st.selectbox("Customer region", sorted(fr.customer_region.unique()))
    st.subheader("Freight as a share of order value, by weight band")
    st.bar_chart(fr[fr.customer_region == region].set_index("weight_band")["freight_to_value"])
    st.dataframe(fr[fr.customer_region == region], hide_index=True)
    st.subheader("Seller state -> customer state lanes (100+ deliveries), worst late rate first")
    st.dataframe(pd.read_csv(PROCESSED_DIR / "route_performance.csv").style.format(
        {"late_rate": "{:.1%}", "freight_to_value": "{:.1%}", "avg_delivery_days": "{:.1f}",
         "avg_promised_days": "{:.1f}", "avg_distance_km": "{:,.0f}"}), hide_index=True)
    ab = report("statistics.json")["simulated_ab_test"]
    with st.expander("Experiment design: priority handling for 2,000+ km orders (SIMULATED)"):
        st.write(f"Base late rate {ab['base_late_rate_long_distance']:.1%}; assumed 25% relative reduction. "
                 f"Orders needed per group for 80% power: **{ab['orders_needed_per_arm_80pct_power']:,}**. "
                 f"Simulated difference {ab['difference']:+.1%} (95% CI {ab['ci95'][0]:+.1%} to {ab['ci95'][1]:+.1%}).")
        st.caption("The outcome is simulated from assumptions; it shows how the test would be sized and read, not a real result.")

else:
    st.title("Customers & sellers")
    seg = pd.read_csv(REPORTS_DIR / "rfm_segments.csv")
    st.subheader("RFM segments")
    st.dataframe(seg.style.format({"revenue": "{:,.0f}", "revenue_share": "{:.1%}", "customer_share": "{:.1%}",
                                   "avg_recency": "{:.0f}", "avg_orders": "{:.2f}"}), hide_index=True)
    st.subheader("Lead funnel by acquisition channel")
    st.dataframe(pd.read_csv(PROCESSED_DIR / "lead_funnel_by_channel.csv"), hide_index=True)
    st.subheader("Seller scorecard (30+ orders)")
    sc = pd.read_csv(PROCESSED_DIR / "seller_scorecard.csv")
    st.dataframe(sc, hide_index=True)
    img = REPORTS_DIR / "figures" / "cohort_retention.png"
    if img.exists():
        st.image(str(img))
