"""
OmniFlow™ Master Pipeline Orchestrator CLI
Unified command-line interface to execute end-to-end data pipelines,
data quality audits, analytical SQL suites, and automated executive dispatches.
"""
import sys
import argparse
import logging
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.generator import main as run_generator
from src.etl import ETLPipeline
from src.automated_reporter import ExecutiveReportingEngine
import unittest

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("OmniFlowMaster")

def run_sql_suite():
    import sqlite3
    import glob
    import pandas as pd
    from src.config import DATABASE_PATH

    print("\n" + "="*70)
    print("EXECUTING OMNIFLOW ADVANCED ANALYTICAL SQL PORTFOLIO")
    print("="*70)
    
    conn = sqlite3.connect(DATABASE_PATH)
    sql_files = sorted(glob.glob("sql/0*.sql"))
    
    for fpath in sql_files:
        if "01_schema" in fpath:
            continue
        fname = Path(fpath).name
        print(f"\n>>> Running Analytical Module: {fname}")
        with open(fpath, "r", encoding="utf-8") as f:
            query = f.read()
        df = pd.read_sql(query, conn)
        print(f"    Returned {len(df)} rows across {len(df.columns)} metric dimensions.")
        print("    Preview:")
        print(df.head(3).to_string(index=False))
        print("-" * 70)
    conn.close()
    print("\n[✓] All 6 Advanced SQL analytical modules completed successfully.")

def run_tests():
    print("\n" + "="*70)
    print("RUNNING AUTOMATED TEST SUITE")
    print("="*70)
    suite = unittest.defaultTestLoader.discover("tests")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if not result.wasSuccessful():
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="OmniFlow Enterprise Data Analytics & Automation Engine")
    parser.add_argument("--all", action="store_true", help="Execute complete pipeline: Data Gen -> ETL -> SQL -> Reports -> Tests")
    parser.add_argument("--generate-data", action="store_true", help="Generate raw multi-source transactional feeds")
    parser.add_argument("--etl", action="store_true", help="Execute ETL pipeline & Data Quality Gatekeeper")
    parser.add_argument("--sql", action="store_true", help="Execute Analytical SQL portfolio queries against warehouse")
    parser.add_argument("--report", action="store_true", help="Generate Executive Flash HTML Dashboard & Markdown Brief")
    parser.add_argument("--test", action="store_true", help="Execute automated test suite")

    args = parser.parse_args()

    # If no flags passed, default to --all
    if not any([args.all, args.generate_data, args.etl, args.sql, args.report, args.test]):
        args.all = True

    print("\n" + "#"*70)
    print("  OMNIFLOW™ ENTERPRISE REVOPS ANALYTICS & AUTOMATION ENGINE")
    print("  Senior Data Analyst Portfolio Framework (5+ Years Experience)")
    print("#"*70 + "\n")

    if args.all or args.generate_data:
        run_generator()

    if args.all or args.etl:
        pipeline = ETLPipeline()
        summary = pipeline.run()

    if args.all or args.sql:
        run_sql_suite()

    if args.all or args.report:
        reporter = ExecutiveReportingEngine()
        reporter.run()

    if args.all or args.test:
        run_tests()

    print("\n" + "="*70)
    print("★ PIPELINE RUN EXECUTION FINISHED SUCCESSFULLY!")
    print("  Warehouse DB:     data/warehouse/omnichannel_warehouse.db")
    print("  DQ Audit Report:  reports/data_quality_report.html")
    print("  Executive Flash:  reports/executive_flash_report.html")
    print("  Executive Brief:  reports/executive_summary.md")
    print("  Power BI DAX:     power_bi/DAX_Measures.dax")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
