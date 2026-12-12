# Tableau build kit — Commercial Intelligence

One focused Tableau report (the Power BI report covers operations). Tableau Public (free) works with CSV files.

## Data
Run the pipeline, then use these files from `data/processed/` and `reports/`:
* `lead_funnel_by_channel.csv` — leads, deals and active sellers per channel
* `seller_scorecard.csv` — sellers with 30+ orders: revenue, late rate, review, status
* `category_performance.csv` — category revenue share, freight burden, review
* `monthly_kpis.csv` — monthly orders, revenue, AOV, MoM and YoY change
* `reports/rfm_segments.csv` — customer segments
* `reports/cohort_retention.csv` — monthly cohort retention

## Sheets
1. **Channel funnel:** bars of leads, closed_deals, sellers_with_sales per channel; label lead_to_deal_pct.
2. **Seller quadrant:** scatter of late_rate (x) vs avg_review (y), size = revenue, colour = seller_status; reference lines at 5% late and 4.0 stars.
3. **Category map:** treemap of revenue by category, colour = freight_to_revenue.
4. **Customer segments:** bar of revenue_share and customer_share per RFM segment (dual axis).
5. **Cohort heatmap:** month-since-first-purchase (columns) × cohort (rows), colour = retention.
6. **Monthly trend:** line of orders and orders_3m_avg by month, tooltip with yoy_orders_pct.

## Dashboard
Combine 1, 2 and 4 on one dashboard with a channel filter acting on the seller quadrant. Publish to Tableau Public and put the link in the README.
