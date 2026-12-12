# SupplySense — Supply Chain & Commercial Analytics

An end-to-end analytics project on **1.56 million rows of real e-commerce data** (Olist, Brazil, 2016–2018):
a PostgreSQL star-schema warehouse, SQL analysis, statistical tests and BI dashboards.
It answers four business questions:

1. **Which orders arrive late, and why?** → delivery driver analysis (late rate by distance, route, seller, month) with chi-square tests
2. **How is demand growing, and when does it peak?** → year-over-year, month-over-month and seasonality reporting with SQL window functions
3. **What does shipping really cost per region?** → freight-to-value analysis by region, weight band and route
4. **Which customers, sellers and marketing channels bring the most value?** → RFM segmentation, cohort retention, seller scorecard, lead funnel

## Key results

| Question | Result |
|---|---|
| Late deliveries | 6.8% of 96,470 delivered orders were late. Orders shipped **2,000+ km** were late **12.0%** of the time vs **4.5%** under 100 km (**2.7x**). Cross-state orders: 8.1% vs 4.5% within a state. |
| Seller concentration | The worst 10% of sellers (63 of 623 with 30+ orders) handled **6.1%** of orders but **15.0%** of late deliveries (late rate 16.7% vs 6.1% for everyone else). |
| Timing | Purchase month is the strongest driver (Cramér's V 0.19): late rates hit 12% in Nov 2017 (Black Friday) and 14–19% in Feb–Mar 2018. |
| Reviews | Late orders average **2.26 stars vs 4.28** on time (95% CI of the difference −2.06 to −1.98). **63%** of late orders get a 1–2 star review vs **9.5%** on time: odds ratio **16x** (95% CI 15.2–17.0). |
| Demand | Orders grew **137%** Jan–Aug 2018 vs Jan–Aug 2017 (revenue +140%). The Black Friday 2017 week was **+173%** above the four weeks before it. Central-West grew fastest (+154%), the North slowest (+64%). |
| Freight | Median freight is **36% of item value** for North customers vs **21%** in the Southeast (Kruskal-Wallis p < 0.001). |
| Marketing | Lead-to-deal conversion differs by channel (χ² p < 0.001, Cramér's V 0.13): paid search 12.3%, organic 11.8%, social 5.6%, email 3.0%. |
| Customers | 94,989 real customers, only **3.0%** bought twice: growth depended on new customers, not repeat buying. |
| Data quality | 9 / 9 automated warehouse checks pass, including a check that revenue is not double-counted. |

Full numbers: [`reports/results_summary.json`](reports/results_summary.json) · method and caveats: [`docs/methodology.md`](docs/methodology.md), [`docs/limitations.md`](docs/limitations.md)

## Screenshots (Streamlit app)

| Delivery drivers | Trends & seasonality |
|---|---|
| ![drivers](dashboards/screenshots/02_delivery_drivers.png) | ![trends](dashboards/screenshots/03_trends_and_seasonality.png) |

More in [`dashboards/screenshots/`](dashboards/screenshots). Power BI and Tableau build kits: [`dashboards/`](dashboards).

## Architecture

```
11 Olist CSVs ─► raw schema (TEXT, checksum, no re-loads) ─► staging (typed, de-duplicated) ─► mart (star schema)
                                                                                               │
                                                                     9 data quality checks ────┤ (stop on failure)
              ┌────────────────────────┬──────────────────────┬───────────────────────┬────────┤
              ▼                        ▼                      ▼                       ▼        ▼
     7 SQL KPI queries      Delivery drivers         Trends & seasonality     Statistical tests   RFM & cohorts
              └──────────────► data/processed/*.csv · mart.agg_route_performance · reports/*.json ◄┘
                                                │
                              Streamlit app · Power BI · Tableau · Excel workbook
```
Details: [`docs/architecture.md`](docs/architecture.md) · tables: [`docs/data_model.md`](docs/data_model.md)

## Tech stack
Python (pandas, NumPy, SciPy) · PostgreSQL 16 · SQL (CTEs, window functions, percentiles) · Power BI (DAX, RLS) · Tableau · Excel · Streamlit · Docker · GitHub Actions · pytest

## Run it

```bash
# 1. Python 3.11+ and a virtual environment
python -m venv .venv
.venv\Scripts\activate            # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

# 2. PostgreSQL (Docker is easiest; or use a local install and edit .env)
docker compose up -d
copy .env.example .env            # macOS/Linux: cp .env.example .env

# 3. Data: download the 11 CSVs into data/raw/  (see data/sources.md)

# 4. Everything: load -> warehouse -> quality checks -> analysis   (~1 minute)
python run_pipeline.py

# 5. App
streamlit run app/streamlit_app.py

# Tests
pytest -q
```

Try it without the full download: set `RAW_DIR=data/sample` in `.env` (5,000-order slice).

## Repository layout
```
src/ingestion        load raw CSVs into PostgreSQL with checksums and column checks
src/transformation   runs sql/transformations (staging → marts → data quality checks)
src/analytics        KPI queries, delivery drivers, trends, statistical tests, RFM and cohorts
sql/                 schema, transformations, 7 analytical queries
app/                 Streamlit app (5 pages)
dashboards/          Power BI and Tableau build kits (DAX measures, page specs)
reports/             results JSON, figures, analytical_findings.xlsx
tests/               unit tests for the analysis helpers + warehouse checks
docs/                requirements, architecture, data dictionary, methodology, limitations
```

## Honest limitations
* Data is 2016–2018 Brazil. Most lateness came from system-wide shocks (Black Friday 2017, Feb–Mar 2018), not from any one seller or route.
* This is observational data: lateness and bad reviews move together strongly, but that alone does not prove cause.
* The A/B test in `src/analytics/statistics.py` is a **simulation** showing how a test would be sized and read — not evidence.
* Freight is what customers paid, used as a stand-in for shipping cost.

Data: Olist, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Raw files are not redistributed here.
