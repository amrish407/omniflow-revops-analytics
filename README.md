# OmniFlow — Omnichannel RevOps Analytics, Pipeline Automation & Power BI Suite

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/SQL-Kimball%20Star%20Schema-003B57?logo=sqlite&logoColor=white" alt="SQL">
  <img src="https://img.shields.io/badge/Power%20BI-3--Page%20Dashboard-F2C811?logo=powerbi&logoColor=black" alt="Power BI">
  <img src="https://img.shields.io/badge/DAX-Measures-512BD4" alt="DAX">
  <img src="https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white" alt="CI/CD">
  <img src="https://img.shields.io/badge/Status-Completed-green" alt="Status">
</p>

<p align="center">
  <strong>An end-to-end Python, SQL, Data Quality Automation, and Power BI portfolio project analyzing omnichannel retail revenue operations, customer lifecycle retention, and payment gateway slippage.</strong>
  <br>
  The pipeline ingests multi-channel raw feeds across 12,000+ orders (January 2023 – December 2024), enforces 21 automated data contract checks, loads a Kimball Star Schema warehouse, executes analytical SQL models, dispatches automated executive reports, and powers a 3-page Power BI dashboard.
</p>

---

## Table of Contents

- [About This Project](#about-this-project)
- [Problem Statement](#problem-statement)
- [Business Questions](#business-questions)
- [Dataset Overview](#dataset-overview)
- [Project Structure](#project-structure)
- [Methodology](#methodology)
  - [1. Automated Data Generation & Quality Gatekeeper](#1-automated-data-generation--quality-gatekeeper)
  - [2. Kimball Warehouse & SQL Business Analysis](#2-kimball-warehouse--sql-business-analysis)
  - [3. KPI Calculation](#3-kpi-calculation)
  - [4. Power BI Dashboard](#4-power-bi-dashboard)
- [Key Findings](#key-findings)
- [Business Recommendations](#business-recommendations)
- [Technical Specifications](#technical-specifications)
- [How to Run & Review the Project](#how-to-run--review-the-project)
- [Limitations](#limitations)
- [Author](#author)

---

## About This Project

This project builds a complete, automated Revenue Operations (RevOps) analytics workflow using **Python** for ingestion and validation, **SQL** for dimensional warehousing and analytical modeling, and **Power BI** for interactive executive reporting.

Rather than relying on a clean static spreadsheet, the project simulates real-world messy enterprise data across five sales channels and five payment processors, quarantines bad records automatically, and turns validated warehouse tables into executive decisions.

The project demonstrates:

- **Automated ETL & Data Quality Contracts:** Ingesting 6 multi-channel CSV feeds, enforcing 21 validation rules (deduplication, orphan key isolation, mixed date parsing, range checks), and generating an HTML/JSON audit scorecard.
- **Kimball Star Schema Modeling:** Transforming staging data into integer-surrogate-keyed dimension and fact tables (`dim_date`, `dim_customer`, `dim_product`, `dim_channel`, `dim_payment_method`, `fact_orders`, `fact_order_items`, `fact_payments`).
- **Advanced SQL Business Analysis:** Answering six core business questions using multi-level CTEs, `NTILE(5)` RFM scoring, `LAG()` trends, sliding window frames, self-joins, and cohort matrices.
- **Power BI & DAX Reporting:** Delivering a three-page dark-themed dashboard (`power_bi/Dashboard.pbix`) built on single-direction Star Schema relationships and grain-safe DAX measures.
- **Automated Executive Delivery & CI/CD:** Generating automated executive Markdown/HTML flash briefings with threshold watchdogs (`src/automated_reporter.py`), unit tests (`tests/test_pipeline.py`), and GitHub Actions CI verification.

---

## Problem Statement

In multi-channel commerce (**In-Store POS, B2B Portal, Web, Amazon Marketplace, and Mobile App**), transactional data arrives fragmented and error-prone—containing duplicate submissions, orphaned customer references, negative prices/quantities, and inconsistent timestamp formats.

At the same time, evaluating top-line gross sales alone hides critical operational leakage: promotional discounting, return-claim drivers, payment gateway checkout failures, and silent churn among high-value repeat customers. This project creates an automated, auditable analytics pipeline that cleans the data upstream and surfaces unified executive, customer, and RevOps insights downstream.

---

## Business Questions

1. **Financial Velocity & Channel Mix:** What is our realized net revenue, gross profit, order volume, and average order value (AOV) across all five sales channels, and how do monthly trends track against a 3-month moving average?
2. **Product Pareto & Margin Drivers:** Which SKUs generate the highest line-item revenue and gross profit, and how do realized margins differ across product categories?
3. **Customer Cohort Retention & RFM Value:** How well do monthly acquisition cohorts retain over 12 months, and which RFM segments (`Champions`, `Loyal Customers`, `At Risk High-Value`) drive the bulk of revenue?
4. **Cross-Sell Product Affinity:** Which product pairs are most frequently purchased together across multi-item baskets for bundling opportunities?
5. **Payment Gateway Slippage & Returns:** How much checkout volume is lost to failed payment attempts across payment processors, what are our effective gateway fee rates, and what are the primary reasons behind merchandise returns?

---

## Dataset Overview

All raw datasets are deterministically generated by [`src/generator.py`](src/generator.py) (`seed=42`) across a 2-year operating window (**January 2023 – December 2024**), with intentional real-world data anomalies injected to test the validation engine.

| Raw Source File (`data/raw/`) | Grain | Raw Rows | Clean Rows Loaded | Key Attributes |
| :--- | :--- | :---: | :---: | :--- |
| `raw_customers.csv` | 1 row / customer | 1,610 | 1,600 | `customer_id`, `customer_name`, `email`, `signup_date`, `customer_tier`, `region`, `acquisition_channel` |
| `raw_products.csv` | 1 row / SKU | 27 | 26 | `product_id`, `product_name`, `category`, `unit_cost`, `retail_price`, `status` |
| `raw_orders.csv` | 1 row / order | 12,015 | 11,799 | `order_id`, `customer_id`, `order_date`, `sales_channel`, `subtotal`, `discount_amount`, `shipping_fee`, `total_amount`, `order_status` |
| `raw_order_items.csv` | 1 row / line item | 24,233 | 23,833 | `item_id`, `order_id`, `product_id`, `quantity`, `unit_price`, `line_total` |
| `raw_payments.csv` | 1 row / payment attempt | 12,000 | 11,799 | `payment_id`, `order_id`, `payment_method`, `payment_status`, `amount`, `gateway_fee`, `processed_at` |
| `raw_returns.csv` | 1 row / return claim | 833 | 822 | `return_id`, `order_id`, `return_date`, `reason`, `refunded_amount`, `restock_status` |

**Generated locally:** The six CSVs in `data/raw/` are synthetic inputs created by `src/generator.py`. Running `python run_pipeline.py --all` also creates the cleaned files in `data/processed/`, the SQLite warehouse in `data/warehouse/`, and generated reports in `reports/`. These runtime outputs are intentionally excluded from the GitHub repository; a clone recreates them when you run the pipeline.

### Data Quality Audit Summary

Across **21 automated checks**, the validator quarantined **867 invalid records** before warehouse loading:
- **10** duplicate `customer_id` records and **15** duplicate `order_id` records removed.
- **1** product with negative retail price (`-99.99`) and **19** line items with `quantity <= 0` filtered.
- **180** orphan orders, **381** orphan line items, **201** orphan payments, and **11** orphan returns isolated.
- **21** orders with negative `total_amount` filtered, and mixed date formats (`ISO`, `DD/MM/YYYY`, `MM-DD-YYYY`) standardized.

---

## Project Structure

```text
omnichannel-revops-data-pipeline/
│
├── .github/workflows/
│   └── pipeline_ci.yml                  # Automated CI/CD verification workflow
│
├── src/
│   ├── __init__.py
│   ├── config.py                        # Paths, DQ contract rules & SLA alert thresholds
│   ├── generator.py                     # Deterministic multi-channel synthetic data generator
│   ├── validator.py                     # 21-check Data Quality Gatekeeper & audit report
│   ├── warehouse_schema.py              # SQLite Star Schema DDL initializer
│   ├── etl.py                           # Extract -> Validate -> Transform -> Load orchestrator
│   └── automated_reporter.py            # Automated HTML & Markdown executive briefing engine
│
├── sql/
│   ├── 01_schema_definition.sql         # Kimball Star Schema DDL & B-Tree indexes
│   ├── 02_rfm_customer_segmentation.sql # NTILE(5) RFM scoring & CRM segmentation
│   ├── 03_cohort_retention_analysis.sql # Monthly cohort retention matrix (Month 0–12)
│   ├── 04_revenue_mrr_mom_trends.sql    # MoM growth %, 3M moving average & run-rate
│   ├── 05_market_basket_affinity.sql    # Self-join cross-sell SKU affinity analysis
│   ├── 06_payment_gateway_slippage.sql  # Gateway failure rates & effective fee take-rate
│   └── 07_pareto_product_analysis.sql   # 80/20 cumulative product revenue & margin tiers
│
├── power_bi/
│   ├── Dashboard.pbix                   # 3-page interactive Power BI Executive Dashboard
│   ├── DAX_Measures.dax                 # Production DAX measure definitions
│   ├── Data_Model_Architecture.md       # Star Schema relationship & grain documentation
│   ├── OmniFlow_Theme.json              # Custom dark theme configuration
│   └── export_powerbi_data.py           # Exports warehouse tables & SQL views for Power BI
│
├── images/
│   ├── Executive Overview.png           # Page 1 Dashboard screenshot
│   ├── Customer Intelligence & RFM.png  # Page 2 Dashboard screenshot
│   └── RevOps & Gateway Slippage.png    # Page 3 Dashboard screenshot
│
│
├── tests/
│   └── test_pipeline.py                 # Unit tests for validator & warehouse integrity
│
├── run_pipeline.py                      # One-command master CLI runner
├── requirements.txt                     # Python dependencies (pandas, numpy, jinja2)
├── .gitignore
└── README.md
```

---

## Methodology

### 1. Automated Data Generation & Quality Gatekeeper

[`run_pipeline.py`](run_pipeline.py) orchestrates raw data generation (`src/generator.py`) followed by the Data Quality Gatekeeper (`src/validator.py`). Every table passes primary key, foreign key, domain, datetime parsing, and numeric boundary validations before staging (`data/processed/`) and warehouse ingestion (`data/warehouse/omnichannel_warehouse.db`).

### 2. Kimball Warehouse & SQL Business Analysis

[`src/etl.py`](src/etl.py) builds a normalized Kimball Star Schema using [`sql/01_schema_definition.sql`](sql/01_schema_definition.sql), then executes six analytical SQL scripts against the warehouse:

| SQL Module | Purpose |
| :--- | :--- |
| `02_rfm_customer_segmentation.sql` | Scores Recency, Frequency, and Monetary value via `NTILE(5)` into 8 CRM segments |
| `03_cohort_retention_analysis.sql` | Computes Month 0–12 active retention rates across 24 monthly acquisition cohorts |
| `04_revenue_mrr_mom_trends.sql` | Tracks monthly net revenue, MoM % change (`LAG()`), 3-month moving average, and cumulative run-rate |
| `05_market_basket_affinity.sql` | Uses self-joins on `fact_order_items` to uncover top co-purchased product pairs |
| `06_payment_gateway_slippage.sql` | Benchmarks payment failure rates, lost checkout volume, and processor fee take-rate % |
| `07_pareto_product_analysis.sql` | Classifies SKUs into Pareto tiers (`Class A`, `Class B`, `Class C`) by cumulative revenue |

[`power_bi/export_powerbi_data.py`](power_bi/export_powerbi_data.py) also exports the Star Schema tables, `fact_returns.csv` (preserving return-claim reason grain), and pre-computed SQL views (`view_*.csv`) into `power_bi/data_sources/`.

### 3. KPI Calculation

Core order, product, payment, and return metrics are defined in [`power_bi/DAX_Measures.dax`](power_bi/DAX_Measures.dax):

| Metric | Grain | Definition / Formula |
| :--- | :--- | :--- |
| **Completed Net Revenue** | Order | `SUMX(fact_orders, total_gross_amount - discount_amount - refunded_amount)` for `order_status = "Completed"` |
| **Gross Profit & Margin %** | Order / Item | `[Completed Net Revenue] - [Completed Order COGS]` and `DIVIDE([Gross Profit], [Completed Net Revenue], 0)` |
| **Average Order Value (AOV)** | Order | `DIVIDE([Completed Net Revenue], [Completed Orders], 0)` |
| **Product Gross Revenue & Margin %** | Line Item | Line-item `quantity * unit_price` and `line_gross_profit / line_gross_revenue` for completed orders |
| **Payment Failure Rate %** | Payment | `DIVIDE([Failed Payment Attempts], [Payment Attempts], 0)` |
| **Effective Gateway Fee %** | Payment | `DIVIDE([Gateway Fees], [Captured Payment Volume], 0)` |
| **Order Return Rate %** | Return / Order | `DIVIDE(DISTINCTCOUNT(fact_returns[order_id]), [Completed Orders], 0)` |

> **Model Guardrail:** Order-level KPIs come from `fact_orders` and product-level KPIs come from `fact_order_items`, because order-level discounts and refunds are not allocated down to individual SKU rows in the source model.

### 4. Power BI Dashboard

The interactive report is [`power_bi/Dashboard.pbix`](power_bi/Dashboard.pbix). It has three pages. The walkthrough below explains each KPI and visual in reading order; the focused images show the relevant part of the page, and the complete page screenshot at the end shows how the visuals fit together.

#### Page 1 ? Executive Overview

This page answers: **How is the business performing overall, and how are revenue and product sales distributed?** The Year and sales channel slicers filter the page. Choose a year or channel to compare the same measures within that selection.

##### KPI cards

**Net Revenue ? 7.83M.** Completed-order revenue after recorded discounts and refunds. This is the realized sales measure used for the executive trend and channel mix.

![Net Revenue KPI card](images/dashboard_breakdown/page1_kpi_net_revenue.png)

**Gross Profit ? 3.04M.** Completed net revenue less the cost of goods sold recorded for completed order items. It is a gross profit measure; it does not subtract operating or other overhead expenses.

![Gross Profit KPI card](images/dashboard_breakdown/page1_kpi_gross_profit.png)

**Gross Margin ? 38.76%.** Gross profit as a share of completed net revenue. It expresses how much of the measured revenue remains after item costs.

![Gross Margin KPI card](images/dashboard_breakdown/page1_kpi_gross_margin.png)

**Completed Orders ? 10K.** Count of orders whose status is Completed. The card is rounded for display; the underlying count is 10,371.

![Completed Orders KPI card](images/dashboard_breakdown/page1_kpi_completed_orders.png)

**Average Order Value ? 755.05.** Completed net revenue divided by completed orders. It is the average realized revenue per completed order.

![Average Order Value KPI card](images/dashboard_breakdown/page1_kpi_average_order_value.png)

##### Charts

**Monthly Net Revenue vs. 3-Month Moving Average.** The bars show completed net revenue over time; the line smooths the recent three-month pattern. Compare a bar with the line to see whether a period is above or below the recent baseline. The Year slicer can narrow the time range. The screenshot shows many bars across the two-year period, so the plotted date granularity may be finer than monthly despite the chart title; verify the date field in Power BI before describing each bar as a month total.

![Monthly revenue trend chart](images/dashboard_breakdown/page1_monthly_revenue_trend.png)

**Net Revenue Mix by Sales Channel.** The donut divides completed net revenue among In-Store POS, B2B Portal, Web, Amazon Marketplace, and Mobile App. The labels show each channel's value and percentage of the total. The near-even shares indicate that revenue is spread across all five channels in this dataset.

![Revenue mix by channel chart](images/dashboard_breakdown/page1_channel_mix.png)

**Top 10 Products by Gross Revenue & Margin.** This table compares product line-item gross revenue, gross profit, and margin. Use it to compare product scale and margin together; the table can be scrolled horizontally to see all displayed measures. Product values are at line-item grain and are not allocated order-level discounts or refunds.

![Top products table](images/dashboard_breakdown/page1_top_products.png)

**Complete Page 1 ? Executive Overview**

![Complete Executive Overview dashboard page](images/Executive%20Overview.png)

---

#### Page 2 ? Customer Intelligence & RFM

This page looks at customer retention, purchasing behavior, and RFM segments (Recency, Frequency, and Monetary value). It does not have KPI cards; the three visuals provide the page's customer-level view.

##### Charts

**Monthly Acquisition Cohort Retention Matrix.** Each row is a customer acquisition month. Columns 0?12 show the share of that cohort active in each elapsed month; Month 0 is the starting cohort baseline. Read across a row to see how activity changes after acquisition, and compare rows to see how cohorts differ. For example, the May 2023 row shows 30.41 in Month 12 (about 30.41%).

![Cohort retention matrix](images/dashboard_breakdown/page2_cohort_retention.png)

**Order Frequency vs. Net Revenue by Customer Tier.** Each dot represents a customer; horizontal position indicates completed order frequency, and color identifies the customer tier. The page screenshot's vertical axis is labeled **?Revenue - 3-Month Moving Avg?**, which does not clearly match the chart title or a customer-level revenue comparison. Treat the vertical values cautiously until the Power BI field/axis label is checked. The intended reading is to compare customer frequency and revenue by tier, but the current axis label makes that interpretation uncertain.

![Customer frequency and revenue scatter chart](images/dashboard_breakdown/page2_customer_frequency_revenue.png)

**Customer Count & Revenue by RFM Segment.** The horizontal bars compare the number of customers across behavioral segments such as Loyal Customers, Champions, and At Risk High-Value. Longer bars mean more customers in that segment. Use the visual to identify the size of each group; consult its tooltips in Power BI for any additional revenue detail.

![Customer count by RFM segment chart](images/dashboard_breakdown/page2_rfm_segments.png)

**Complete Page 2 ? Customer Intelligence & RFM**

![Complete Customer Intelligence and RFM dashboard page](images/Customer%20Intelligence%20%26%20RFM.png)

---

#### Page 3 ? RevOps & Gateway Slippage

This page focuses on payment failures, gateway fees, and product returns. The sales channel slicer filters the page's payment and return analysis.

##### KPI cards

**Failed Payment Attempts ? 722.** Number of payment records marked Failed. These are unsuccessful attempts, rather than completed orders.

![Failed Payment Attempts KPI card](images/dashboard_breakdown/page3_kpi_failed_attempts.png)

**Failed Payment Volume ? 596.03K.** Amount associated with failed payment attempts. It represents checkout value that did not get captured in the payment data; it should not be read as guaranteed recoverable revenue.

![Failed Payment Volume KPI card](images/dashboard_breakdown/page3_kpi_failed_volume.png)

**Payment Failure Rate ? 6.12%.** Failed payment attempts divided by all payment attempts. This shows how often an attempt failed in the recorded payment data.

![Payment Failure Rate KPI card](images/dashboard_breakdown/page3_kpi_failure_rate.png)

**Total Gateway Fees ? 233.12K.** Sum of the recorded payment gateway fees. The underlying measure includes fees in the payment table, including records that may not represent captured sales.

![Total Gateway Fees KPI card](images/dashboard_breakdown/page3_kpi_gateway_fees.png)

**Order Return Rate ? 7.93%.** Unique return claims divided by completed orders, as defined by the report measure. Since return claims and completed orders have different record grains, use this as the project's reported indicator rather than a claim that 7.93% of all orders were necessarily returned under every business definition.

![Order Return Rate KPI card](images/dashboard_breakdown/page3_kpi_return_rate.png)

##### Charts

**Return Claims by Primary Return Reason.** The columns compare claim counts for Wrong Size/Fit, Item Not as Described, Late Delivery, Buyer Remorse, and Defective Item. Taller bars indicate more claims for that reason. The chart helps prioritize investigation of common customer-reported reasons; it does not by itself establish the cause of a return.

![Return claims by reason chart](images/dashboard_breakdown/page3_return_reasons.png)

**Payment Processor Failure Rate, Lost Volume & Fee %.** Columns show the amount associated with failed payments by processor. The lines show payment failure rate and effective gateway fee percentage. Read the legend and separate axes carefully: volume is an amount, while the lines are rates. Compare processors across all three measures to distinguish the largest failed volume from the highest failure or fee rate.

![Payment processor performance chart](images/dashboard_breakdown/page3_processor_performance.png)

**Complete Page 3 ? RevOps & Gateway Slippage**

![Complete Revenue Operations, Gateway Health and Returns dashboard page](images/RevOps%20%26%20Gateway%20Slippage.png)

---

## Key Findings

### 1. Balanced Omnichannel Revenue & Margin Drivers
- Completed transactions generated **$7.83M** in net realized revenue across **10,371 completed orders** (`$755.05` AOV), split nearly evenly across **In-Store POS (20.43%)**, **B2B Portal (20.17%)**, **Web (19.94%)**, **Amazon Marketplace (19.81%)**, and **Mobile App (19.64%)**.
- **Top 3 SKUs** (*Smart Watch Gen 3*, *Merino Wool Crewneck*, *Performance Running Tee*) delivered **23.78%** of catalog revenue at **57%–63%** realized gross margins.

### 2. Customer Retention & RFM Concentration
- **Champions (267)** and **Loyal Customers (332)** represent **37.46%** of active customers yet generate **53.81%** (`$4.63M`) of total RFM segment revenue.
- **62 At-Risk High-Value** customers (averaging **6.90 orders** and **$5,189** spend) have gone **~238 days** without a repeat purchase, putting **$321.7K** in historical value at risk of churn.

### 3. Payment Gateway Slippage & Return Leakage
- A **6.12%** payment failure rate caused **$596,028** in lost checkout volume across **722 failed attempts**, with **PayPal (`$127.7K`)** and **Apple Pay (`$127.2K`)** carrying the largest dollar loss and **Credit Card** showing the highest failure rate (**6.36%**).
- **Wrong Size/Fit (184 claims, `$157.4K`)** and **Item Not as Described (172 claims, `$137.2K`)** represent **43.3%** of all return claims.

### 4. Automated Data Quality Impact
- The validation engine intercepted **867 dirty records** (duplicate keys, orphan FKs, negative totals/prices, mixed timestamps) without failing pipeline execution or distorting downstream Power BI metrics.

---

## Business Recommendations

1. **Deploy Automated Payment Fallback Routing:** Trigger secondary processor fallback and smart retry logic for failed **Credit Card, PayPal, and Apple Pay** checkouts to recover a share of the **$596K** failed checkout volume.
2. **Launch Targeted Win-Back & Tier Upgrade Campaigns:** Run automated retention incentives for the **62 At-Risk High-Value** accounts and **154 Need Attention** customers, and offer VIP perks to high-frequency `Standard` tier buyers.
3. **Reduce Sizing & Listing-Driven Returns:** Improve size-fit guides and product description accuracy on top-returned Apparel and Electronics items to curb the **43.3%** of returns tied to fit and expectation gaps.
4. **Promote High-Margin Cross-Sell Bundles:** Use SQL market-basket affinity pairs (e.g., *Webcam 4K + Aluminum Laptop Stand*) in post-cart upsells to raise basket size and protect gross margins.

---

## Technical Specifications

| Component | Technology / Approach |
| :--- | :--- |
| Data Ingestion & Generation | Python (`pandas`, `numpy`) |
| Data Quality Validation | Custom 21-rule Contract Gatekeeper (`src/validator.py`) |
| Data Warehouse | SQLite Kimball Star Schema (`sql/01_schema_definition.sql`) |
| Business Analysis | Analytical SQL (CTEs, `NTILE(5)`, `LAG()`, sliding windows, self-joins) |
| BI Dashboard & Measures | Microsoft Power BI Desktop & DAX (`power_bi/Dashboard.pbix`) |
| Automated Reporting | Python HTML & Markdown Briefing Engine (`src/automated_reporter.py`) |
| Testing & CI/CD | Python `unittest` (`tests/test_pipeline.py`) & GitHub Actions |

---

## How to Run & Review the Project

### 1. Clone & Set Up Environment
```bash
git clone https://github.com/amrish407/omniflow-revops-analytics.git
cd omniflow-revops-analytics

python -m venv venv
# Windows (PowerShell): .\venv\Scripts\Activate.ps1
# macOS / Linux:      source venv/bin/activate

pip install -r requirements.txt
```

### 2. Run the Full End-to-End Pipeline
```bash
python run_pipeline.py --all
```
This command creates the runtime folders and regenerates the synthetic raw feeds, cleaned staging files, SQLite warehouse, data quality and executive reports, and analytical results. It then runs the unit tests. You do not need to download or commit the generated `data/` and `reports/` files.

**Run individual stages:**

```bash
python run_pipeline.py --generate-data  # Create data/raw/*.csv
python run_pipeline.py --etl            # Validate raw data and build data/processed/ and data/warehouse/
python run_pipeline.py --sql            # Run analytical SQL against the built warehouse
python run_pipeline.py --report         # Generate reports/ outputs
python run_pipeline.py --test           # Run unit tests
```

Run the stages in that order when working modularly. `--etl`, `--sql`, and `--report` depend on outputs from earlier stages.

### 3. Open the Power BI Dashboard & Automated Reports
- **Power BI:** Open [`power_bi/Dashboard.pbix`](power_bi/Dashboard.pbix) in Microsoft Power BI Desktop. The saved dashboard is included in the repository. To refresh it, run `python power_bi/export_powerbi_data.py` after `--all`; this creates the untracked CSV files in `power_bi/data_sources/`. If Power BI requests a source path, point it to that folder in your clone.
- **Generated reports:** After the pipeline runs, read `reports/executive_summary.md` or open `reports/executive_flash_report.html` and `reports/data_quality_report.html` locally in a browser. These files are generated locally and are not committed.

---

## Limitations

- **Synthetic Simulation:** Transactions, customers, and payment logs are synthetically generated (`src/generator.py`) to realistically model multi-channel anomalies rather than representing live proprietary company data.
- **Discount & Refund Allocation:** Order-level discounts and refunds live on `fact_orders` rather than `fact_order_items`, so SKU-level visuals evaluate gross line-item revenue and gross profit rather than post-discount SKU net revenue.
- **Simulated Alert Dispatch:** `src/automated_reporter.py` simulates executive email delivery locally in the CLI rather than connecting to a live SMTP server or Slack webhook.
- **Local Warehouse Engine:** Built on SQLite for zero-setup portability; scaling to multi-million-row daily streams would migrate the DDL to Snowflake or BigQuery with dbt and Airflow orchestration.

---

## Author

**Amrish**

- GitHub: [@amrish407](https://github.com/amrish407)

<p align="center">
  <strong>OmniFlow — Omnichannel RevOps Analytics, Pipeline Automation & Power BI Suite</strong>
  <br>
  Python • SQL • Kimball Star Schema • Power BI • DAX • Automated Reporting
</p>
