"""
OmniFlow Power BI Data Exporter
Extracts Kimball Star Schema tables and advanced analytical query views
from the SQLite data warehouse into clean, high-performance CSV feeds for Power BI Desktop.
"""
import sqlite3
import glob
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
WAREHOUSE_DB = BASE_DIR / "data" / "warehouse" / "omnichannel_warehouse.db"
OUTPUT_DIR = BASE_DIR / "power_bi" / "data_sources"
SQL_DIR = BASE_DIR / "sql"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def export_star_schema_tables(conn):
    print("[*] Exporting Kimball Star Schema tables for Power BI...")
    tables = [
        "dim_date",
        "dim_customer",
        "dim_product",
        "dim_channel",
        "dim_payment_method",
        "fact_orders",
        "fact_order_items",
        "fact_payments"
    ]
    for table in tables:
        df = pd.read_sql(f"SELECT * FROM {table}", conn)
        out_csv = OUTPUT_DIR / f"{table}.csv"
        df.to_csv(out_csv, index=False)
        print(f"    [+] {table}.csv ({len(df):,} rows)")

    # Keep return claims at their natural grain so Power BI can analyze reasons
    # instead of relying only on the returned flag on fact_orders.
    returns_path = BASE_DIR / "data" / "processed" / "stg_returns.csv"
    if returns_path.exists():
        returns = pd.read_csv(returns_path)
        returns.to_csv(OUTPUT_DIR / "fact_returns.csv", index=False)
        print(f"    [+] fact_returns.csv ({len(returns):,} rows)")

def export_analytical_views(conn):
    print("\n[*] Exporting Advanced Analytical Views for Power BI...")
    sql_files = {
        "view_rfm_segments.csv": SQL_DIR / "02_rfm_customer_segmentation.sql",
        "view_cohort_retention.csv": SQL_DIR / "03_cohort_retention_analysis.sql",
        "view_monthly_trends.csv": SQL_DIR / "04_revenue_mrr_mom_trends.sql",
        "view_product_affinity.csv": SQL_DIR / "05_market_basket_affinity.sql",
        "view_gateway_performance.csv": SQL_DIR / "06_payment_gateway_slippage.sql",
        "view_pareto_analysis.csv": SQL_DIR / "07_pareto_product_analysis.sql"
    }

    for filename, sql_path in sql_files.items():
        if sql_path.exists():
            with open(sql_path, "r", encoding="utf-8") as f:
                query = f.read()
            df = pd.read_sql(query, conn)
            out_csv = OUTPUT_DIR / filename
            df.to_csv(out_csv, index=False)
            print(f"    [+] {filename} ({len(df):,} rows)")

def main():
    if not WAREHOUSE_DB.exists():
        print(f"[!] Error: Warehouse database not found at {WAREHOUSE_DB}")
        print("    Run 'python run_pipeline.py --all' first to build the warehouse.")
        return

    conn = sqlite3.connect(WAREHOUSE_DB)
    export_star_schema_tables(conn)
    export_analytical_views(conn)
    conn.close()
    print(f"\n[✓] All Power BI data feeds successfully exported to: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
