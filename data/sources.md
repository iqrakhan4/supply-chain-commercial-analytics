# Data sources

| Dataset | Files | Rows | Licence |
|---|---|---|---|
| [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) | 9 CSVs (orders, items, payments, reviews, customers, sellers, products, geolocation, category names) | 1,551,698 | CC BY-NC-SA 4.0 |
| [Marketing Funnel by Olist](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist) | 2 CSVs (marketing qualified leads, closed deals) | 8,842 | CC BY-NC-SA 4.0 |

Total: **11 tables, 1,560,540 rows**, orders placed Sep 2016 – Oct 2018. The two datasets join on `seller_id`.

## How to get the files
1. Sign in to Kaggle and open both links above.
2. Click **Download** on each, unzip, and put all 11 CSV files in `data/raw/`.
3. Or with the Kaggle CLI:
   ```
   kaggle datasets download -d olistbr/brazilian-ecommerce -p data/raw --unzip
   kaggle datasets download -d olistbr/marketing-funnel-olist -p data/raw --unzip
   ```

The raw files are not committed to this repository (size and licence). `data/sample/` holds a
5,000-order slice made by `scripts/make_sample.py`, used by the automated tests.

## What is NOT in the data
Shipping cost paid by the marketplace, carrier names and warehouse locations do not exist in Olist.
Freight paid by the customer is used as the stand-in for shipping cost.
