# Architecture

## Layers
| Layer | Schema | What happens | Code |
|---|---|---|---|
| Raw | `raw` | 11 CSVs loaded as-is (all TEXT) with PostgreSQL COPY. File checksum stored in `ops.loaded_files`; an unchanged file is never loaded twice. Expected columns are checked first. | `src/ingestion/load_raw.py` |
| Staging | `staging` | Types cast, text trimmed, duplicate reviews resolved (latest per order), 1M geolocation points reduced to one median point per postcode, bad coordinates outside Brazil dropped. | `sql/transformations/01_staging.sql` |
| Mart | `mart` | Star schema: dimensions (customer, seller, product, geography, date) and facts (orders, items, payments, deliveries, reviews, leads). Items and payments are aggregated separately before joining, to avoid double-counting revenue. | `sql/transformations/02_marts.sql` |
| Quality | `ops` | 9 checks written to `ops.data_quality_checks`; the pipeline stops if one fails. | `sql/transformations/03_quality_checks.sql` |
| Analysis | `mart`, files | KPI query results, driver tables and route performance (`mart.agg_route_performance`) written as tables and CSVs, so BI tools read them like any other source. | `src/analytics/*` |
| Ops log | `ops` | Every step's status, row count and duration in `ops.pipeline_runs`. | `src/db.py` |

## Flow
```
data/raw/*.csv
   │  load_raw.py (COPY, checksum, column checks)
   ▼
raw.*  ──01_staging.sql──►  staging.*  ──02_marts.sql──►  mart.dim_* / mart.fact_*
                                                          │
                                   03_quality_checks.sql ─┤ (stop on failure)
                                                          ▼
          kpis.py            ─► 7 SQL queries ─► data/processed/*.csv + analytical_findings.xlsx
          delivery_drivers.py ─► late rate by band, chi-square, correlations ─► mart.agg_route_performance
          trends.py          ─► YoY / MoM / seasonality ─► reports/trends.json
          statistics.py / segmentation.py ─► reports/
                                                          │
                       Streamlit · Power BI · Tableau · reports/analytical_findings.xlsx
```

## Re-running
`python run_pipeline.py` runs all steps (~1 minute on a laptop). `--from transform|analytics` restarts from a later step.
CI (`.github/workflows/tests.yml`) builds the warehouse from the 5,000-order sample on every push and runs the tests.
