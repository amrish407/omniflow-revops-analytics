"""
Data Quality & Validation Engine
Enterprise-grade data contract validation, constraint checks, and audit logging.
"""
import sys
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Tuple
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.config import DQ_THRESHOLDS, REPORTS_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("DataQualityEngine")

class DataQualityValidator:
    def __init__(self):
        self.audit_results: List[Dict[str, Any]] = []
        self.overall_passed = True

    def log_check(self, dataset_name: str, check_name: str, passed: bool, severity: str, details: str, failed_count: int = 0):
        status = "PASSED" if bool(passed) else "FAILED"
        if not passed and severity == "CRITICAL":
            self.overall_passed = False
            
        record = {
            "dataset": str(dataset_name),
            "check": str(check_name),
            "status": status,
            "severity": str(severity),
            "details": str(details),
            "failed_count": int(failed_count)
        }
        self.audit_results.append(record)
        log_func = logger.info if passed else (logger.error if severity == "CRITICAL" else logger.warning)
        log_func(f"[{dataset_name}] {check_name}: {status} ({details})")

    def validate_customers(self, df: pd.DataFrame) -> Tuple[bool, pd.DataFrame]:
        logger.info("Validating Customers dataset...")
        clean_df = df.copy()
        
        # 1. Null Primary Key check
        null_pk = clean_df["customer_id"].isnull().sum()
        self.log_check("customers", "PK_NotNull_customer_id", null_pk == 0, "CRITICAL", f"Found {null_pk} null IDs", null_pk)
        clean_df = clean_df.dropna(subset=["customer_id"])

        # 2. Duplicate Primary Key check
        dupes = clean_df.duplicated(subset=["customer_id"]).sum()
        self.log_check("customers", "PK_Unique_customer_id", dupes == 0, "HIGH", f"Found {dupes} duplicate customer_ids", dupes)
        clean_df = clean_df.drop_duplicates(subset=["customer_id"], keep="first")

        # 3. Email null rate check
        email_null_rate = clean_df["email"].isnull().mean()
        self.log_check("customers", "Completeness_email", email_null_rate <= DQ_THRESHOLDS["max_null_percentage"], "MEDIUM", f"Null rate: {email_null_rate:.2%}", int(email_null_rate * len(clean_df)))

        # 4. Clean strings & standardize
        clean_df["customer_tier"] = clean_df["customer_tier"].astype(str).str.strip().str.title()
        clean_df["region"] = clean_df["region"].astype(str).str.strip().str.title()
        clean_df["acquisition_channel"] = clean_df["acquisition_channel"].astype(str).str.strip().str.title()
        clean_df["signup_date"] = pd.to_datetime(clean_df["signup_date"], errors="coerce")

        return True, clean_df

    def validate_products(self, df: pd.DataFrame) -> Tuple[bool, pd.DataFrame]:
        logger.info("Validating Products dataset...")
        clean_df = df.copy()

        # 1. Primary Key uniqueness & nulls
        null_pk = clean_df["product_id"].isnull().sum()
        self.log_check("products", "PK_NotNull_product_id", null_pk == 0, "CRITICAL", f"Found {null_pk} null IDs", null_pk)
        clean_df = clean_df.dropna(subset=["product_id"])

        dupes = clean_df.duplicated(subset=["product_id"]).sum()
        self.log_check("products", "PK_Unique_product_id", dupes == 0, "HIGH", f"Found {dupes} duplicate product_ids", dupes)
        clean_df = clean_df.drop_duplicates(subset=["product_id"], keep="first")

        # 2. Positive Price Check
        neg_price = (clean_df["retail_price"] <= 0).sum()
        self.log_check("products", "ValueRange_PositivePrice", neg_price == 0, "HIGH", f"Found {neg_price} items with price <= 0", neg_price)
        # Fix or filter: quarantine negative prices
        clean_df = clean_df[clean_df["retail_price"] > 0]

        # 3. Unit cost check
        neg_cost = (clean_df["unit_cost"] <= 0).sum()
        self.log_check("products", "ValueRange_PositiveCost", neg_cost == 0, "HIGH", f"Found {neg_cost} items with cost <= 0", neg_cost)
        clean_df = clean_df[clean_df["unit_cost"] > 0]

        clean_df["category"] = clean_df["category"].astype(str).str.strip().str.title()
        return True, clean_df

    def validate_orders(self, df: pd.DataFrame, valid_customer_ids: set) -> Tuple[bool, pd.DataFrame]:
        logger.info("Validating Orders dataset...")
        clean_df = df.copy()

        # 1. Null Primary Key check
        null_pk = clean_df["order_id"].isnull().sum()
        self.log_check("orders", "PK_NotNull_order_id", null_pk == 0, "CRITICAL", f"Found {null_pk} null IDs", null_pk)
        clean_df = clean_df.dropna(subset=["order_id"])

        # 2. Duplicate order_id check
        dupes = clean_df.duplicated(subset=["order_id"]).sum()
        self.log_check("orders", "PK_Unique_order_id", dupes == 0, "HIGH", f"Found {dupes} duplicate orders", dupes)
        clean_df = clean_df.drop_duplicates(subset=["order_id"], keep="first")

        # 3. Referential integrity: customer_id exists
        orphans = (~clean_df["customer_id"].isin(valid_customer_ids)).sum()
        self.log_check("orders", "FK_Exists_customer_id", orphans == 0, "HIGH", f"Found {orphans} orphan orders with non-existent customers", orphans)
        clean_df = clean_df[clean_df["customer_id"].isin(valid_customer_ids)]

        # 4. Standardize sales channel
        clean_df["sales_channel"] = clean_df["sales_channel"].astype(str).str.strip().str.title()
        invalid_channels = (~clean_df["sales_channel"].str.lower().isin([c.lower() for c in DQ_THRESHOLDS["allowed_channels"]])).sum()
        self.log_check("orders", "DomainCheck_SalesChannel", invalid_channels == 0, "MEDIUM", f"Found {invalid_channels} unrecognized channels", invalid_channels)

        # 5. Robust multi-format Date Parsing
        clean_df["order_timestamp"] = pd.to_datetime(clean_df["order_date"], format="mixed", errors="coerce")
        null_dates = clean_df["order_timestamp"].isnull().sum()
        self.log_check("orders", "Completeness_order_timestamp", null_dates == 0, "HIGH", f"Found {null_dates} unparseable timestamps", null_dates)
        clean_df = clean_df.dropna(subset=["order_timestamp"])

        # 6. Value bounds
        neg_totals = (clean_df["total_amount"] < 0).sum()
        self.log_check("orders", "ValueRange_PositiveTotal", neg_totals == 0, "HIGH", f"Found {neg_totals} orders with negative total", neg_totals)
        clean_df = clean_df[clean_df["total_amount"] >= 0]

        return True, clean_df

    def validate_order_items(self, df: pd.DataFrame, valid_order_ids: set, valid_product_ids: set) -> Tuple[bool, pd.DataFrame]:
        logger.info("Validating Order Items dataset...")
        clean_df = df.copy()

        # 1. Null Primary Key check
        null_pk = clean_df["item_id"].isnull().sum()
        self.log_check("order_items", "PK_NotNull_item_id", null_pk == 0, "CRITICAL", f"Found {null_pk} null IDs", null_pk)
        clean_df = clean_df.dropna(subset=["item_id"])

        # 2. Referential integrity: order_id exists
        orphan_orders = (~clean_df["order_id"].isin(valid_order_ids)).sum()
        self.log_check("order_items", "FK_Exists_order_id", orphan_orders == 0, "HIGH", f"Found {orphan_orders} line items without valid order", orphan_orders)
        clean_df = clean_df[clean_df["order_id"].isin(valid_order_ids)]

        # 3. Referential integrity: product_id exists
        orphan_prods = (~clean_df["product_id"].isin(valid_product_ids)).sum()
        self.log_check("order_items", "FK_Exists_product_id", orphan_prods == 0, "HIGH", f"Found {orphan_prods} line items with unknown product_id", orphan_prods)
        clean_df = clean_df[clean_df["product_id"].isin(valid_product_ids)]

        # 4. Quantity validation
        neg_qty = (clean_df["quantity"] <= 0).sum()
        self.log_check("order_items", "ValueRange_PositiveQuantity", neg_qty == 0, "HIGH", f"Found {neg_qty} line items with quantity <= 0", neg_qty)
        clean_df = clean_df[clean_df["quantity"] > 0]

        return True, clean_df

    def validate_payments(self, df: pd.DataFrame, valid_order_ids: set) -> Tuple[bool, pd.DataFrame]:
        logger.info("Validating Payments dataset...")
        clean_df = df.copy()

        null_pk = clean_df["payment_id"].isnull().sum()
        self.log_check("payments", "PK_NotNull_payment_id", null_pk == 0, "CRITICAL", f"Found {null_pk} null payment_ids", null_pk)
        clean_df = clean_df.dropna(subset=["payment_id"])

        orphan_orders = (~clean_df["order_id"].isin(valid_order_ids)).sum()
        self.log_check("payments", "FK_Exists_order_id", orphan_orders == 0, "HIGH", f"Found {orphan_orders} payments for unknown orders", orphan_orders)
        clean_df = clean_df[clean_df["order_id"].isin(valid_order_ids)]

        clean_df["payment_method"] = clean_df["payment_method"].astype(str).str.strip().str.title()
        clean_df["processed_at"] = pd.to_datetime(clean_df["processed_at"], errors="coerce")

        return True, clean_df

    def validate_returns(self, df: pd.DataFrame, valid_order_ids: set) -> Tuple[bool, pd.DataFrame]:
        logger.info("Validating Returns dataset...")
        clean_df = df.copy()

        null_pk = clean_df["return_id"].isnull().sum()
        self.log_check("returns", "PK_NotNull_return_id", null_pk == 0, "CRITICAL", f"Found {null_pk} null return_ids", null_pk)
        clean_df = clean_df.dropna(subset=["return_id"])

        orphan_orders = (~clean_df["order_id"].isin(valid_order_ids)).sum()
        self.log_check("returns", "FK_Exists_order_id", orphan_orders == 0, "HIGH", f"Found {orphan_orders} returns for unknown orders", orphan_orders)
        clean_df = clean_df[clean_df["order_id"].isin(valid_order_ids)]

        clean_df["return_date"] = pd.to_datetime(clean_df["return_date"], errors="coerce")
        return True, clean_df

    def generate_audit_report(self) -> Dict[str, Any]:
        total_checks = int(len(self.audit_results))
        passed_checks = int(sum(1 for r in self.audit_results if r["status"] == "PASSED"))
        failed_checks = int(total_checks - passed_checks)
        total_anomalies = int(sum(int(r["failed_count"]) for r in self.audit_results))
        pass_rate = float(round((passed_checks / total_checks * 100), 2)) if total_checks > 0 else 0.0

        summary = {
            "total_checks": total_checks,
            "passed_checks": passed_checks,
            "failed_checks": failed_checks,
            "total_anomalies_quarantined": total_anomalies,
            "data_health_score_pct": pass_rate,
            "critical_status": "HEALTHY" if self.overall_passed else "ATTENTION_REQUIRED",
            "details": self.audit_results
        }

        # Write machine-readable JSON
        json_path = REPORTS_DIR / "data_quality_audit.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=4)

        # Write human-readable HTML Audit Report
        self._write_html_report(summary)

        logger.info(f"Data Quality Audit Completed. Pass Rate: {pass_rate:.1f}%. Anomalies Quarantined: {total_anomalies}")
        return summary

    def _write_html_report(self, summary: Dict[str, Any]):
        html_path = REPORTS_DIR / "data_quality_report.html"
        rows_html = ""
        for r in summary["details"]:
            badge_class = "badge-pass" if r["status"] == "PASSED" else "badge-fail"
            severity_class = f"sev-{r['severity'].lower()}"
            rows_html += f"""
            <tr>
                <td><strong>{r['dataset']}</strong></td>
                <td><code>{r['check']}</code></td>
                <td><span class="badge {badge_class}">{r['status']}</span></td>
                <td><span class="badge {severity_class}">{r['severity']}</span></td>
                <td>{r['details']}</td>
                <td style="text-align: right; font-weight: bold;">{r['failed_count']}</td>
            </tr>
            """

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>OmniFlow Data Quality & Governance Scorecard</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 24px; }}
        .container {{ max-width: 1100px; margin: 0 auto; }}
        .header {{ border-bottom: 1px solid #334155; padding-bottom: 16px; margin-bottom: 24px; display: flex; justify-content: space-between; align-items: center; }}
        h1 {{ margin: 0; font-size: 24px; color: #38bdf8; }}
        .timestamp {{ color: #94a3b8; font-size: 14px; }}
        .metrics-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 24px; }}
        .metric-card {{ background: #1e293b; padding: 18px; border-radius: 8px; border: 1px solid #334155; text-align: center; }}
        .metric-val {{ font-size: 28px; font-weight: 700; color: #f1f5f9; margin-top: 6px; }}
        .metric-label {{ font-size: 13px; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.5px; }}
        table {{ width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 8px; overflow: hidden; border: 1px solid #334155; }}
        th, td {{ padding: 12px 16px; text-align: left; font-size: 14px; border-bottom: 1px solid #334155; }}
        th {{ background: #0f172a; color: #cbd5e1; font-weight: 600; text-transform: uppercase; font-size: 12px; }}
        tr:hover {{ background: #243248; }}
        .badge {{ padding: 4px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; text-transform: uppercase; }}
        .badge-pass {{ background: #065f46; color: #34d399; }}
        .badge-fail {{ background: #881337; color: #fda4af; }}
        .sev-critical {{ background: #7f1d1d; color: #fca5a5; }}
        .sev-high {{ background: #78350f; color: #fcd34d; }}
        .sev-medium {{ background: #1e3a8a; color: #93c5fd; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <h1>OmniFlow™ Automated Data Quality & Governance Audit</h1>
                <div class="timestamp">Pipeline Run Execution Audit & Data Contract Verification</div>
            </div>
            <div>
                <span class="badge badge-pass" style="font-size: 14px; padding: 8px 16px;">{summary['critical_status']}</span>
            </div>
        </div>

        <div class="metrics-grid">
            <div class="metric-card">
                <div class="metric-label">Total Contract Checks</div>
                <div class="metric-val">{summary['total_checks']}</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Checks Passed</div>
                <div class="metric-val" style="color: #34d399;">{summary['passed_checks']}</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Anomalies Filtered</div>
                <div class="metric-val" style="color: #f59e0b;">{summary['total_anomalies_quarantined']}</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Data Health Score</div>
                <div class="metric-val" style="color: #38bdf8;">{summary['data_health_score_pct']}%</div>
            </div>
        </div>

        <table>
            <thead>
                <tr>
                    <th>Domain</th>
                    <th>Assertion / Test Name</th>
                    <th>Status</th>
                    <th>Severity</th>
                    <th>Audit Findings</th>
                    <th style="text-align: right;">Records Caught</th>
                </tr>
            </thead>
            <tbody>
                {rows_html}
            </tbody>
        </table>
    </div>
</body>
</html>
"""
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)

