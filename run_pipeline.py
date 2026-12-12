"""Runs the whole SupplySense pipeline end to end.

    python run_pipeline.py                  # everything
    python run_pipeline.py --from analytics # skip loading, rerun only the analysis

Writes a one-page summary of every headline number to reports/results_summary.json.
"""
import argparse
import json
import time
import warnings

from src.config import REPORTS_DIR, SQL_DIR
from src.db import query, run_sql_file

warnings.filterwarnings("ignore")

STEPS = ["setup", "ingest", "transform", "analytics"]


def main(start):
    t0 = time.time()
    todo = STEPS[STEPS.index(start):]
    if "setup" in todo:
        run_sql_file("schema.sql")
    if "ingest" in todo:
        from src.ingestion import load_raw
        load_raw.run()
    if "transform" in todo:
        from src.transformation import build_marts
        build_marts.run()
    if "analytics" in todo:
        from src.analytics import delivery_drivers, kpis, segmentation, statistics, trends
        kpis.run(); delivery_drivers.run(); trends.run(); statistics.run(); segmentation.run()
    summarise(time.time() - t0)


def summarise(seconds):
    load = lambda f: json.loads((REPORTS_DIR / f).read_text())  # noqa: E731
    dd, tr, st, sg = (load("delivery_drivers.json"), load("trends.json"),
                      load("statistics.json"), load("segmentation.json"))
    counts = query("SELECT table_name, row_count FROM ops.loaded_files ORDER BY row_count DESC")
    dist = dd["drivers"]["distance_band"]["bands"]
    sc = dd["seller_concentration"]
    fr = st["freight_by_region"]["median_freight_ratio_by_region"]
    summary = {
        "source_rows_loaded": int(counts.row_count.sum()),
        "source_tables": int(len(counts)),
        "orders": int(counts.set_index("table_name").row_count["orders"]),
        "marketing_leads": int(counts.set_index("table_name").row_count["marketing_qualified_leads"]),
        "dq_checks_passed": query("SELECT COUNT(*) FILTER (WHERE passed) p, COUNT(*) n FROM ops.data_quality_checks").iloc[0].to_dict(),
        "sql_analytical_queries": len(list((SQL_DIR / "analytical_queries").glob("*.sql"))),
        "delivery": {"delivered_orders": dd["orders"], "late_rate": round(dd["overall_late_rate"], 4),
                     "late_rate_under_100km": round(dist[0]["late_rate"], 4),
                     "late_rate_2000km_plus": round(dist[-1]["late_rate"], 4),
                     "far_vs_near_ratio": round(dd["distance_late_ratio_far_vs_near"], 1),
                     "strongest_driver": dd["drivers_ranked_by_effect"][0],
                     "worst_10pct_sellers_share_of_orders": round(sc["their_share_of_orders"], 3),
                     "worst_10pct_sellers_share_of_late": round(sc["their_share_of_late"], 3),
                     "routes_reported": dd["routes_100plus_orders"]},
        "trends": {"yoy_orders_growth_pct": tr["yoy_jan_aug"]["orders_growth_pct"],
                   "yoy_revenue_growth_pct": tr["yoy_jan_aug"]["revenue_growth_pct"],
                   "black_friday_uplift_pct": tr["black_friday_2017"]["uplift_pct"],
                   "peak_month": tr["peak_month"]},
        "freight": {"median_freight_to_value_by_region": fr},
        "simulated_ab_test": {"orders_needed_per_arm": st["simulated_ab_test"]["orders_needed_per_arm_80pct_power"],
                              "p_value": round(st["simulated_ab_test"]["p_value"], 4)},
        "channel_conversion_cramers_v": round(st["channel_conversion"]["cramers_v"], 3),
        "reviews": {"late_mean": round(st["late_vs_reviews"]["mean_score_late"], 2),
                    "on_time_mean": round(st["late_vs_reviews"]["mean_score_on_time"], 2),
                    "bad_review_odds_ratio": round(st["bad_review_odds"]["odds_ratio_late"], 1),
                    "bad_review_rate_late": round(st["bad_review_odds"]["bad_review_rate_late"], 3),
                    "bad_review_rate_on_time": round(st["bad_review_odds"]["bad_review_rate_on_time"], 3)},
        "customers": {"unique": sg["customers"], "repeat_rate": round(sg["repeat_customer_rate"], 4)},
        "pipeline_seconds": round(seconds, 1),
    }
    (REPORTS_DIR / "results_summary.json").write_text(json.dumps(summary, indent=2, default=float))
    print(json.dumps(summary, indent=2, default=float))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", default="setup", choices=STEPS)
    main(ap.parse_args().start)
