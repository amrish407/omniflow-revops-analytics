"""
OmniFlow Analytics - Global Configuration Module
Senior Data Analyst Enterprise Project
"""
import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
WAREHOUSE_DIR = DATA_DIR / "warehouse"
REPORTS_DIR = BASE_DIR / "reports"
SQL_DIR = BASE_DIR / "sql"

# Database Connection
DATABASE_PATH = WAREHOUSE_DIR / "omnichannel_warehouse.db"

# Data Quality Thresholds
DQ_THRESHOLDS = {
    "max_null_percentage": 0.05,       # Max 5% nulls allowed on optional fields
    "max_orphan_rate": 0.00,          # 0% orphan foreign keys allowed
    "min_order_amount": 0.01,         # Minimum valid transaction value
    "max_discount_pct": 0.80,         # Maximum 80% discount allowed
    "allowed_channels": ["Web", "Mobile App", "In-Store POS", "Amazon Marketplace", "B2B Portal"],
    "allowed_payment_methods": ["Credit Card", "PayPal", "Apple Pay", "Stripe Checkout", "Bank Wire", "COD"],
    "allowed_order_statuses": ["Completed", "Pending", "Cancelled", "Refunded", "Processing"],
    "allowed_payment_statuses": ["Captured", "Failed", "Pending", "Chargeback"]
}

# Automated Alert Configuration
ALERT_CONFIG = {
    "daily_revenue_drop_threshold": 0.20, # Alert if daily revenue drops > 20% vs 7-day MA
    "payment_failure_rate_threshold": 0.08, # Alert if payment gateway failure rate exceeds 8%
    "refund_rate_threshold": 0.06 # Alert if refund rate exceeds 6%
}

# Ensure directories exist
for folder in [RAW_DATA_DIR, PROCESSED_DATA_DIR, WAREHOUSE_DIR, REPORTS_DIR]:
    os.makedirs(folder, exist_ok=True)
