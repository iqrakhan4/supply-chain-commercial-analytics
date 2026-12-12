"""Step 1 - load the 11 Olist CSV files, unchanged, into the `raw` schema.

* every column is stored as TEXT: the raw layer never changes the source
* the file's checksum is stored, so re-running skips files that were already loaded
* expected columns are checked first; a renamed or missing column stops the run
"""
import hashlib

import pandas as pd
from sqlalchemy import text

from src.config import RAW_DIR, RAW_FILES
from src.db import copy_dataframe, engine, pipeline_step

EXPECTED_COLUMNS = {
    "orders": {"order_id", "customer_id", "order_status", "order_purchase_timestamp",
               "order_delivered_customer_date", "order_estimated_delivery_date"},
    "order_items": {"order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"},
    "order_payments": {"order_id", "payment_sequential", "payment_type", "payment_value"},
    "order_reviews": {"review_id", "order_id", "review_score"},
    "customers": {"customer_id", "customer_unique_id", "customer_state"},
    "sellers": {"seller_id", "seller_state"},
    "products": {"product_id", "product_category_name", "product_weight_g"},
    "geolocation": {"geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng"},
    "category_translation": {"product_category_name", "product_category_name_english"},
    "marketing_qualified_leads": {"mql_id", "first_contact_date", "origin"},
    "closed_deals": {"mql_id", "seller_id", "won_date", "business_segment"},
}


def checksum(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def already_loaded(name, digest):
    with engine().connect() as conn:
        row = conn.execute(text("SELECT 1 FROM ops.loaded_files WHERE table_name=:t AND checksum=:c"),
                           {"t": name, "c": digest}).first()
    return row is not None


def load_one(name, filename):
    path = RAW_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"{path} not found - see data/sources.md for download steps")
    digest = checksum(path)
    if already_loaded(name, digest):
        print(f"  skip {name}: same file already loaded")
        return 0
    df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    missing = EXPECTED_COLUMNS[name] - set(df.columns)
    if missing:
        raise ValueError(f"{filename} is missing columns {missing}")
    df = df.replace({"": None})
    cols = ", ".join(f'"{c}" TEXT' for c in df.columns)
    with engine().begin() as conn:
        conn.exec_driver_sql(f'DROP TABLE IF EXISTS raw."{name}" CASCADE')
        conn.exec_driver_sql(f'CREATE TABLE raw."{name}" ({cols})')
    copy_dataframe(df, name, "raw")
    with engine().begin() as conn:
        conn.execute(text("DELETE FROM ops.loaded_files WHERE table_name=:t"), {"t": name})
        conn.execute(text("INSERT INTO ops.loaded_files(table_name, file_name, checksum, row_count) "
                          "VALUES (:t, :f, :c, :n)"), {"t": name, "f": filename, "c": digest, "n": len(df)})
    print(f"  loaded {name}: {len(df):,} rows")
    return len(df)


def run():
    with pipeline_step("ingest_raw") as info:
        info["rows"] = sum(load_one(n, f) for n, f in RAW_FILES.items())


if __name__ == "__main__":
    run()
