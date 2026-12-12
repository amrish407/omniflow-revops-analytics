# OmniFlow™ Power BI Data Model Architecture

## 1. Dimensional Architecture Overview (Kimball Star Schema)
The Power BI semantic layer is built strictly adhering to Kimball Star Schema principles. This structure maximizes VertiPaq engine compression, eliminates bidirectional cross-filtering ambiguities, and guarantees blazing-fast DAX execution across millions of rows.

```
       +-----------------------+
       |       dim_date        |
       |-----------------------|
       | PK: date_key (Int)    |
       +-----------------------+
                   | 1
                   |
                   | *
+---------------------------------------+          +------------------------+
|              fact_orders              | 1      * |    fact_order_items    |
|---------------------------------------|----------|------------------------|
| PK: order_key (Int)                   |          | PK: order_item_key     |
| FK: customer_key  --------+           |          | FK: order_key          |
| FK: order_date_key        |           |          | FK: product_key ---+   |
| FK: channel_key           |           |          | FK: order_date_key |   |
| FK: payment_method_key    |           |          | quantity, price... |   |
| gross_amount, discount... |           |          +--------------------+   |
+---------------------------------------+                                   |
       | 1                  | 1                                             |
       |                    |                                               |
       | *                  | *                                             |
+-----------------+   +---------------------+                  +-------------------+
|  dim_customer   |   |     dim_channel     |                  |    dim_product    |
|-----------------|   |---------------------|                  |-------------------|
| PK: customer_key|   | PK: channel_key     |                  | PK: product_key   |
+-----------------+   +---------------------+                  +-------------------+
```

---

## 2. Table Relationships & Cardinality Configuration

| From Table (Many / Fact) | Foreign Key Column | To Table (One / Dimension) | Primary Key Column | Cardinality | Cross-filter Direction | Active? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `fact_orders` | `order_date_key` | `dim_date` | `date_key` | Many-to-One (*:1) | Single | **Active** |
| `fact_orders` | `customer_key` | `dim_customer` | `customer_key` | Many-to-One (*:1) | Single | **Active** |
| `fact_orders` | `channel_key` | `dim_channel` | `channel_key` | Many-to-One (*:1) | Single | **Active** |
| `fact_orders` | `payment_method_key` | `dim_payment_method` | `payment_method_key` | Many-to-One (*:1) | Single | **Active** |
| `fact_order_items`| `order_key` | `fact_orders` | `order_key` | Many-to-One (*:1) | Single | **Active** |
| `fact_order_items`| `product_key` | `dim_product` | `product_key` | Many-to-One (*:1) | Single | **Active** |
| `fact_order_items`| `order_date_key` | `dim_date` | `date_key` | Many-to-One (*:1) | Single | Inactive (Role-playing) |
| `fact_payments` | `order_key` | `fact_orders` | `order_key` | Many-to-One (*:1) | Single | **Active** |
| `fact_payments` | `payment_method_key` | `dim_payment_method` | `payment_method_key` | Many-to-One (*:1) | Single | **Active** |
| `fact_returns` | `order_id` | `fact_orders` | `order_id` | Many-to-One (*:1) | Single | **Active** |

---

## 3. Best Practices Applied
1. **Single-Direction Filtering**: No bidirectional (`Both`) cross-filtering. This prevents accidental table scanning performance degradation and ambiguity loops.
2. **Surrogate Keys**: Integer keys (`customer_key`, `date_key`, `product_key`) are used for relationships rather than heavy text strings (`CUST-00012`), achieving optimal VertiPaq dictionary compression.
3. **Dedicated DAX Measure Table**: All DAX measures are consolidated in a dedicated empty measure table (`_DAX_Measures`), organized into display folders.
4. **Mark as Date Table**: `dim_date` is marked as an official Date Table in Power BI using `dim_date[calendar_date]` as the unique date identifier, allowing full native DAX time intelligence functions (`TOTALYTD`, `SAMEPERIODLASTYEAR`).
