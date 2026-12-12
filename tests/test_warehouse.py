"""Checks against the loaded PostgreSQL warehouse (skipped when no database is available)."""
from conftest import requires_db


@requires_db
def test_all_quality_checks_pass():
    from src.db import query
    df = query("SELECT check_name, passed FROM ops.data_quality_checks")
    assert len(df) >= 9 and df.passed.all(), df[~df.passed]


@requires_db
def test_no_revenue_fan_out():
    from src.db import query
    a = query("SELECT SUM(price) s FROM mart.fact_order_items").s[0]
    b = query("SELECT SUM(items_value) s FROM mart.fact_orders").s[0]
    assert abs(float(a) - float(b)) < 1


@requires_db
def test_route_table_has_only_lanes_with_enough_orders():
    from src.db import query
    r = query("SELECT MIN(deliveries) m, COUNT(*) n FROM mart.agg_route_performance").iloc[0]
    assert r.n > 0 and r.m >= 100
