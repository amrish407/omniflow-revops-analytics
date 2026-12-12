"""
OmniFlow Test Suite
Verifies data quality validator logic, ETL integrity, and warehouse consistency.
"""
import unittest
import sqlite3
import pandas as pd
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.config import DATABASE_PATH
from src.validator import DataQualityValidator

class TestDataQualityValidator(unittest.TestCase):
    def setUp(self):
        self.validator = DataQualityValidator()

    def test_customer_validation_dedup(self):
        df = pd.DataFrame([
            {"customer_id": "C-1", "customer_name": "Alice", "email": "a@a.com", "signup_date": "2023-01-01", "customer_tier": "gold", "region": "north", "acquisition_channel": "web"},
            {"customer_id": "C-1", "customer_name": "Alice Duplicate", "email": "a@a.com", "signup_date": "2023-01-01", "customer_tier": "gold", "region": "north", "acquisition_channel": "web"},
            {"customer_id": "C-2", "customer_name": "Bob", "email": None, "signup_date": "2023-01-02", "customer_tier": "silver", "region": "south", "acquisition_channel": "organic"}
        ])
        passed, clean_df = self.validator.validate_customers(df)
        self.assertTrue(passed)
        self.assertEqual(len(clean_df), 2)
        self.assertEqual(clean_df.iloc[0]["customer_tier"], "Gold")

    def test_product_negative_price_filter(self):
        df = pd.DataFrame([
            {"product_id": "P-1", "product_name": "Desk", "category": "Home", "unit_cost": 50.0, "retail_price": 100.0, "status": "Active"},
            {"product_id": "P-2", "product_name": "Bad Item", "category": "Home", "unit_cost": 20.0, "retail_price": -10.0, "status": "Active"}
        ])
        passed, clean_df = self.validator.validate_products(df)
        self.assertTrue(passed)
        self.assertEqual(len(clean_df), 1)
        self.assertEqual(clean_df.iloc[0]["product_id"], "P-1")

    def test_order_orphan_customer_filter(self):
        df = pd.DataFrame([
            {"order_id": "O-1", "customer_id": "C-1", "order_date": "2023-05-01 10:00:00", "sales_channel": "Web", "subtotal": 100.0, "discount_amount": 0.0, "shipping_fee": 10.0, "total_amount": 110.0, "order_status": "Completed"},
            {"order_id": "O-2", "customer_id": "C-UNKNOWN", "order_date": "2023-05-01 11:00:00", "sales_channel": "Web", "subtotal": 50.0, "discount_amount": 0.0, "shipping_fee": 10.0, "total_amount": 60.0, "order_status": "Completed"}
        ])
        valid_customers = {"C-1"}
        passed, clean_df = self.validator.validate_orders(df, valid_customers)
        self.assertTrue(passed)
        self.assertEqual(len(clean_df), 1)
        self.assertEqual(clean_df.iloc[0]["order_id"], "O-1")

class TestWarehouseIntegrity(unittest.TestCase):
    def test_warehouse_tables_exist_and_populated(self):
        self.assertTrue(DATABASE_PATH.exists(), "Warehouse database file does not exist!")
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()

        tables = ["dim_date", "dim_customer", "dim_product", "dim_channel", "dim_payment_method", "fact_orders", "fact_order_items", "fact_payments"]
        for t in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {t}")
            cnt = cursor.fetchone()[0]
            self.assertGreater(cnt, 0, f"Table {t} should not be empty!")
        conn.close()

if __name__ == "__main__":
    unittest.main()
