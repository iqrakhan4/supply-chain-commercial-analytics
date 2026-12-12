"""Builds data/sample/: a small, consistent 5,000-order slice of the raw files.
Used by CI and for a quick local try-out (RAW_DIR=data/sample python run_pipeline.py --from setup)."""
import pandas as pd

from src.config import RAW_DIR, RAW_FILES, ROOT

OUT = ROOT / "data" / "sample"
OUT.mkdir(exist_ok=True)
read = lambda k: pd.read_csv(RAW_DIR / RAW_FILES[k], dtype=str, encoding="utf-8-sig")  # noqa: E731

orders = read("orders").sample(5000, random_state=42)
ids = set(orders.order_id)
items = read("order_items").query("order_id in @ids")
pays = read("order_payments").query("order_id in @ids")
reviews = read("order_reviews").query("order_id in @ids")
customers = read("customers").query("customer_id in @orders.customer_id")
sellers = read("sellers").query("seller_id in @items.seller_id")
products = read("products").query("product_id in @items.product_id")
zips = set(customers.customer_zip_code_prefix) | set(sellers.seller_zip_code_prefix)
geo = read("geolocation").query("geolocation_zip_code_prefix in @zips").groupby("geolocation_zip_code_prefix").head(5)
mql = read("marketing_qualified_leads").sample(1000, random_state=42)
deals = read("closed_deals").query("mql_id in @mql.mql_id")
for key, df in {"orders": orders, "order_items": items, "order_payments": pays, "order_reviews": reviews,
                "customers": customers, "sellers": sellers, "products": products, "geolocation": geo,
                "category_translation": read("category_translation"), "marketing_qualified_leads": mql,
                "closed_deals": deals}.items():
    df.to_csv(OUT / RAW_FILES[key], index=False)
    print(key, len(df))
