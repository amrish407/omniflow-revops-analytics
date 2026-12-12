"""
OmniFlow Production ETL Engine
Extracts multi-source raw feeds, executes data quality gatekeeper, transforms to Star Schema, loads to Warehouse.
"""
import sys
import sqlite3
import logging
from pathlib import Path
import datetime
import pandas as pd
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.config import (
    RAW_DATA_DIR, PROCESSED_DATA_DIR, DATABASE_PATH
)
from src.validator import DataQualityValidator
from src.warehouse_schema import init_warehouse_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ETLPipeline")

class ETLPipeline:
    def __init__(self):
        self.validator = DataQualityValidator()
        self.conn = None

    def run(self):
        logger.info("=== STARTING OMNIFLOW ENTERPRISE ETL PIPELINE ===")
        
        # 1. Initialize warehouse schema
        init_warehouse_db()
        self.conn = sqlite3.connect(DATABASE_PATH)

        # 2. Extract raw feeds
        raw_cust, raw_prod, raw_orders, raw_items, raw_payments, raw_returns = self.extract()

        # 3. Validate & Cleanse
        clean_cust, clean_prod, clean_orders, clean_items, clean_payments, clean_returns = self.validate(
            raw_cust, raw_prod, raw_orders, raw_items, raw_payments, raw_returns
        )

        # 4. Transform to Star Schema Dimensions & Facts
        dim_date = self.build_dim_date(clean_orders["order_timestamp"])
        dim_cust = self.build_dim_customer(clean_cust)
        dim_prod = self.build_dim_product(clean_prod)
        dim_chan = self.build_dim_channel(clean_orders["sales_channel"])
        dim_paym = self.build_dim_payment_method(clean_payments["payment_method"])

        # 5. Load Dimensions & Retrieve Surrogate Keys
        self.load_dimension("dim_date", dim_date)
        self.load_dimension("dim_customer", dim_cust)
        self.load_dimension("dim_product", dim_prod)
        self.load_dimension("dim_channel", dim_chan)
        self.load_dimension("dim_payment_method", dim_paym)

        # Map surrogate keys to build fact tables
        fact_orders, fact_items, fact_payments = self.build_facts(
            clean_orders, clean_items, clean_payments, clean_returns
        )

        # 6. Load Fact Tables
        self.load_fact("fact_orders", fact_orders)
        self.load_fact("fact_order_items", fact_items)
        self.load_fact("fact_payments", fact_payments)

        # 7. Generate Audit Artifacts & Close
        audit_summary = self.validator.generate_audit_report()
        self.conn.close()

        logger.info("=== ETL PIPELINE COMPLETED SUCCESSFULLY ===")
        return audit_summary

    def extract(self):
        logger.info("Extracting raw CSV feeds...")
        raw_cust = pd.read_csv(RAW_DATA_DIR / "raw_customers.csv")
        raw_prod = pd.read_csv(RAW_DATA_DIR / "raw_products.csv")
        raw_orders = pd.read_csv(RAW_DATA_DIR / "raw_orders.csv")
        raw_items = pd.read_csv(RAW_DATA_DIR / "raw_order_items.csv")
        raw_payments = pd.read_csv(RAW_DATA_DIR / "raw_payments.csv")
        raw_returns = pd.read_csv(RAW_DATA_DIR / "raw_returns.csv")
        return raw_cust, raw_prod, raw_orders, raw_items, raw_payments, raw_returns

    def validate(self, raw_cust, raw_prod, raw_orders, raw_items, raw_payments, raw_returns):
        logger.info("Executing Data Quality Validation Gatekeeper...")
        _, clean_cust = self.validator.validate_customers(raw_cust)
        _, clean_prod = self.validator.validate_products(raw_prod)

        valid_cust_ids = set(clean_cust["customer_id"])
        _, clean_orders = self.validator.validate_orders(raw_orders, valid_cust_ids)

        valid_order_ids = set(clean_orders["order_id"])
        valid_prod_ids = set(clean_prod["product_id"])

        _, clean_items = self.validator.validate_order_items(raw_items, valid_order_ids, valid_prod_ids)
        _, clean_payments = self.validator.validate_payments(raw_payments, valid_order_ids)
        _, clean_returns = self.validator.validate_returns(raw_returns, valid_order_ids)

        # Staging: Save cleaned data snapshots
        clean_cust.to_csv(PROCESSED_DATA_DIR / "stg_customers.csv", index=False)
        clean_prod.to_csv(PROCESSED_DATA_DIR / "stg_products.csv", index=False)
        clean_orders.to_csv(PROCESSED_DATA_DIR / "stg_orders.csv", index=False)
        clean_items.to_csv(PROCESSED_DATA_DIR / "stg_order_items.csv", index=False)
        clean_payments.to_csv(PROCESSED_DATA_DIR / "stg_payments.csv", index=False)
        clean_returns.to_csv(PROCESSED_DATA_DIR / "stg_returns.csv", index=False)

        return clean_cust, clean_prod, clean_orders, clean_items, clean_payments, clean_returns

    def build_dim_date(self, order_timestamps: pd.Series) -> pd.DataFrame:
        logger.info("Generating Comprehensive dim_date calendar...")
        min_date = order_timestamps.min().date() - datetime.timedelta(days=7)
        max_date = order_timestamps.max().date() + datetime.timedelta(days=7)
        
        date_range = pd.date_range(start=min_date, end=max_date, freq="D")
        records = []
        for d in date_range:
            date_key = int(d.strftime("%Y%m%d"))
            records.append({
                "date_key": date_key,
                "calendar_date": d.strftime("%Y-%m-%d"),
                "year": d.year,
                "quarter": d.quarter,
                "month": d.month,
                "month_name": d.strftime("%B"),
                "day_of_month": d.day,
                "day_of_week": d.dayofweek + 1, # 1=Mon, 7=Sun
                "day_name": d.strftime("%A"),
                "is_weekend": 1 if d.dayofweek >= 5 else 0,
                "is_q4_peak": 1 if d.month in [11, 12] else 0
            })
        return pd.DataFrame(records)

    def build_dim_customer(self, df: pd.DataFrame) -> pd.DataFrame:
        dim = df[["customer_id", "customer_name", "email", "signup_date", "customer_tier", "region", "acquisition_channel"]].copy()
        dim["signup_date"] = pd.to_datetime(dim["signup_date"]).dt.strftime("%Y-%m-%d")
        dim["signup_year_month"] = pd.to_datetime(dim["signup_date"]).dt.strftime("%Y-%m")
        return dim

    def build_dim_product(self, df: pd.DataFrame) -> pd.DataFrame:
        dim = df[["product_id", "product_name", "category", "unit_cost", "retail_price", "status"]].copy()
        dim["target_margin_pct"] = np.round((dim["retail_price"] - dim["unit_cost"]) / dim["retail_price"] * 100, 2)
        return dim

    def build_dim_channel(self, channel_series: pd.Series) -> pd.DataFrame:
        channels = channel_series.unique().tolist()
        def classify_channel(ch):
            ch_low = ch.lower()
            if "web" in ch_low or "app" in ch_low:
                return "Digital Native"
            elif "pos" in ch_low or "store" in ch_low:
                return "Physical Retail"
            elif "marketplace" in ch_low or "amazon" in ch_low:
                return "Third-Party Marketplace"
            else:
                return "B2B Direct"

        records = [{"channel_name": c, "channel_type": classify_channel(c)} for c in channels]
        return pd.DataFrame(records)

    def build_dim_payment_method(self, method_series: pd.Series) -> pd.DataFrame:
        methods = method_series.unique().tolist()
        def classify_method(m):
            m_low = m.lower()
            if "apple" in m_low or "paypal" in m_low or "stripe" in m_low:
                return "Digital Wallet / Gateway"
            elif "card" in m_low:
                return "Credit / Debit Card"
            elif "wire" in m_low:
                return "Bank Transfer"
            else:
                return "Cash on Delivery"

        records = [{"method_name": m, "method_category": classify_method(m)} for m in methods]
        return pd.DataFrame(records)

    def load_dimension(self, table_name: str, df: pd.DataFrame):
        logger.info(f"Loading Dimension table: {table_name} ({len(df)} rows)...")
        # Clear existing dimension rows for fresh idempotent run
        cursor = self.conn.cursor()
        cursor.execute(f"DELETE FROM {table_name}")
        self.conn.commit()
        df.to_sql(table_name, self.conn, if_exists="append", index=False)

    def build_facts(self, clean_orders, clean_items, clean_payments, clean_returns):
        logger.info("Resolving foreign key relationships and building Facts...")
        # Read surrogate keys from warehouse
        cust_map = pd.read_sql("SELECT customer_id, customer_key FROM dim_customer", self.conn).set_index("customer_id")["customer_key"].to_dict()
        prod_map = pd.read_sql("SELECT product_id, product_key, unit_cost FROM dim_product", self.conn).set_index("product_id")
        chan_map = pd.read_sql("SELECT channel_name, channel_key FROM dim_channel", self.conn).set_index("channel_name")["channel_key"].to_dict()
        paym_map = pd.read_sql("SELECT method_name, payment_method_key FROM dim_payment_method", self.conn).set_index("method_name")["payment_method_key"].to_dict()

        # Build returns lookup
        returns_lookup = clean_returns.set_index("order_id")["refunded_amount"].to_dict()

        # Build primary payment method lookup for order
        primary_pay = clean_payments.sort_values("processed_at").groupby("order_id").first().reset_index()
        order_pay_map = primary_pay.set_index("order_id")["payment_method"].to_dict()

        # 1. Fact Orders
        fact_orders = clean_orders.copy()
        fact_orders["customer_key"] = fact_orders["customer_id"].map(cust_map)
        fact_orders["order_date_key"] = fact_orders["order_timestamp"].dt.strftime("%Y%m%d").astype(int)
        fact_orders["channel_key"] = fact_orders["sales_channel"].map(chan_map)
        
        fact_orders["payment_method_name"] = fact_orders["order_id"].map(order_pay_map).fillna("Credit Card")
        fact_orders["payment_method_key"] = fact_orders["payment_method_name"].map(paym_map)

        fact_orders["total_gross_amount"] = fact_orders["total_amount"]
        fact_orders["is_returned"] = fact_orders["order_id"].apply(lambda oid: 1 if oid in returns_lookup else 0)
        fact_orders["refunded_amount"] = fact_orders["order_id"].apply(lambda oid: returns_lookup.get(oid, 0.0))

        order_cols = [
            "order_id", "customer_key", "order_date_key", "order_timestamp",
            "channel_key", "payment_method_key", "subtotal", "discount_amount",
            "shipping_fee", "total_gross_amount", "order_status", "is_returned", "refunded_amount"
        ]
        fact_orders_df = fact_orders[order_cols].copy()
        fact_orders_df["order_timestamp"] = fact_orders_df["order_timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")

        # Load fact_orders to DB so we can map order_key to order_id
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM fact_orders")
        self.conn.commit()
        fact_orders_df.to_sql("fact_orders", self.conn, if_exists="append", index=False)

        # Retrieve order_key map
        order_key_map = pd.read_sql("SELECT order_id, order_key FROM fact_orders", self.conn).set_index("order_id")["order_key"].to_dict()
        order_date_map = pd.read_sql("SELECT order_id, order_date_key FROM fact_orders", self.conn).set_index("order_id")["order_date_key"].to_dict()

        # 2. Fact Order Items
        fact_items = clean_items.copy()
        fact_items["order_key"] = fact_items["order_id"].map(order_key_map)
        fact_items = fact_items.dropna(subset=["order_key"])
        fact_items["order_key"] = fact_items["order_key"].astype(int)

        fact_items["product_key"] = fact_items["product_id"].map(prod_map["product_key"].to_dict())
        fact_items["unit_cost"] = fact_items["product_id"].map(prod_map["unit_cost"].to_dict())
        fact_items["order_date_key"] = fact_items["order_id"].map(order_date_map)

        fact_items["line_gross_revenue"] = fact_items["quantity"] * fact_items["unit_price"]
        fact_items["line_total_cost"] = fact_items["quantity"] * fact_items["unit_cost"]
        fact_items["line_gross_profit"] = fact_items["line_gross_revenue"] - fact_items["line_total_cost"]

        item_cols = [
            "item_id", "order_key", "product_key", "order_date_key", "quantity",
            "unit_price", "unit_cost", "line_gross_revenue", "line_total_cost", "line_gross_profit"
        ]
        fact_items_df = fact_items[item_cols].copy()

        # 3. Fact Payments
        fact_pay = clean_payments.copy()
        fact_pay["order_key"] = fact_pay["order_id"].map(order_key_map)
        fact_pay = fact_pay.dropna(subset=["order_key"])
        fact_pay["order_key"] = fact_pay["order_key"].astype(int)
        fact_pay["payment_method_key"] = fact_pay["payment_method"].map(paym_map)
        fact_pay["processed_at"] = fact_pay["processed_at"].dt.strftime("%Y-%m-%d %H:%M:%S")

        pay_cols = ["payment_id", "order_key", "payment_method_key", "payment_status", "amount", "gateway_fee", "processed_at"]
        fact_pay_df = fact_pay[pay_cols].copy()

        return fact_orders_df, fact_items_df, fact_pay_df

    def load_fact(self, table_name: str, df: pd.DataFrame):
        logger.info(f"Loading Fact table: {table_name} ({len(df)} rows)...")
        if table_name != "fact_orders": # fact_orders loaded during key mapping
            cursor = self.conn.cursor()
            cursor.execute(f"DELETE FROM {table_name}")
            self.conn.commit()
            df.to_sql(table_name, self.conn, if_exists="append", index=False)

def main():
    pipeline = ETLPipeline()
    summary = pipeline.run()
    print("\n" + "="*50)
    print("ETL PIPELINE RUN SUMMARY")
    print("="*50)
    print(f"Data Health Score: {summary['data_health_score_pct']}%")
    print(f"Checks Passed:     {summary['passed_checks']} / {summary['total_checks']}")
    print(f"Anomalies Caught:  {summary['total_anomalies_quarantined']}")
    print(f"Status:            {summary['critical_status']}")
    print("="*50)

if __name__ == "__main__":
    main()
