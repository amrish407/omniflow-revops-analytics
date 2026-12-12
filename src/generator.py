"""
Synthetic Enterprise Data Generator
Simulates realistic multi-channel retail/e-commerce raw data with real-world anomalies.
"""
import sys
from pathlib import Path

# Ensure root is in sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import random
import datetime
import numpy as np
import pandas as pd
from src.config import RAW_DATA_DIR

# Seed for reproducible realistic data
random.seed(42)
np.random.seed(42)

def generate_customers(n=1500) -> pd.DataFrame:
    regions = ["North America", "Europe", "Asia-Pacific", "Latin America", "Middle East"]
    tiers = ["Standard", "Silver", "Gold", "Platinum"]
    acq_channels = ["Organic Search", "Paid Social", "Google Ads", "Influencer", "Referral", "Email Campaign"]
    
    start_date = datetime.date(2023, 1, 1)
    
    customers = []
    for i in range(1, n + 1):
        cust_id = f"CUST-{i:05d}"
        reg_days = random.randint(0, 720)
        reg_date = start_date + datetime.timedelta(days=reg_days)
        
        # Introduce occasional messy data
        tier = random.choice(tiers)
        channel = random.choice(acq_channels)
        region = random.choice(regions)
        
        # 3% chance of dirty casing / whitespace
        if random.random() < 0.03:
            channel = f"  {channel.upper()}  "
        if random.random() < 0.02:
            region = region.lower()
            
        customers.append({
            "customer_id": cust_id,
            "customer_name": f"Client_{i}",
            "email": f"user_{i}@company{random.randint(1, 50)}.com" if random.random() > 0.02 else None, # 2% null email
            "signup_date": reg_date.strftime("%Y-%m-%d"),
            "customer_tier": tier,
            "region": region,
            "acquisition_channel": channel
        })
    
    df = pd.DataFrame(customers)
    # Inject a few duplicates
    duplicates = df.sample(n=10, random_state=42)
    df = pd.concat([df, duplicates], ignore_index=True)
    return df

def generate_products(n=80) -> pd.DataFrame:
    categories = {
        "Electronics": ["Pro Wireless Earbuds", "Ultra HD Monitor 27in", "Mechanical Keyboard", "USB-C Dual Dock", "Noise-Cancelling Headphones", "Webcam 4K", "Smart Watch Gen 3"],
        "Apparel": ["Merino Wool Crewneck", "Performance Running Tee", "Waterproof Shell Jacket", "Slim Fit Denim", "Breathable Yoga Pants", "Everyday Canvas Sneakers"],
        "Home & Living": ["Ergonomic Desk Chair", "Adjustable Standing Desk", "Ceramic Pour-Over Set", "Ambient LED Desk Lamp", "Air Purifier HEPA Pro"],
        "Fitness": ["Adjustable Dumbbell Set", "Smart Jump Rope", "Resistance Bands Pro Kit", "Hydration Stainless Flask 32oz", "Recovery Foam Roller"],
        "Office Supplies": ["Hardcover Dot-Grid Notebook", "Aluminum Laptop Stand", "Precision Stylus Pen", "Noise-Dampening Desk Mat"]
    }
    
    products = []
    prod_counter = 1
    for cat, items in categories.items():
        for item in items:
            prod_id = f"SKU-{prod_counter:04d}"
            base_cost = round(random.uniform(12.0, 320.0), 2)
            margin = random.uniform(0.35, 0.65)
            retail_price = round(base_cost / (1 - margin), 2)
            
            # Anomaly injection: 1 dirty price
            if prod_counter == 5:
                retail_price = -99.99 # Negative price anomaly
            
            products.append({
                "product_id": prod_id,
                "product_name": item,
                "category": cat,
                "unit_cost": base_cost,
                "retail_price": retail_price,
                "status": "Active" if random.random() > 0.08 else "Discontinued"
            })
            prod_counter += 1
            if prod_counter > n:
                break
    return pd.DataFrame(products)

def generate_orders_and_items(customers_df: pd.DataFrame, products_df: pd.DataFrame, n_orders=10000):
    channels = ["Web", "Mobile App", "In-Store POS", "Amazon Marketplace", "B2B Portal"]
    valid_customer_ids = customers_df["customer_id"].unique().tolist()
    valid_products = products_df[products_df["retail_price"] > 0].to_dict(orient="records")
    
    start_date = datetime.datetime(2023, 1, 1, 0, 0, 0)
    
    orders = []
    order_items = []
    payments = []
    returns = []
    
    line_item_counter = 1
    payment_counter = 1
    return_counter = 1
    
    for i in range(1, n_orders + 1):
        order_id = f"ORD-{20230000 + i}"
        
        # Realistic date simulation with seasonality (Q4 spike)
        day_offset = random.randint(0, 725)
        order_timestamp = start_date + datetime.timedelta(
            days=day_offset,
            hours=random.randint(6, 23),
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59)
        )
        
        # 1.5% chance of orphan customer_id
        if random.random() < 0.015:
            cust_id = f"CUST-99999" # Orphan foreign key
        else:
            cust_id = random.choice(valid_customer_ids)
            
        channel = random.choice(channels)
        # Dirty formatting in channel
        if random.random() < 0.04:
            channel = f" {channel.lower()} "
            
        # Number of items in this basket
        basket_size = random.choices([1, 2, 3, 4, 5, 6], weights=[0.45, 0.28, 0.14, 0.07, 0.04, 0.02])[0]
        chosen_prods = random.sample(valid_products, k=min(basket_size, len(valid_products)))
        
        subtotal = 0.0
        for p in chosen_prods:
            qty = random.choices([1, 2, 3, 4], weights=[0.75, 0.18, 0.05, 0.02])[0]
            
            # Anomaly injection: 0.1% chance of 0 or negative quantity
            if random.random() < 0.001:
                qty = -1
                
            line_total = round(qty * p["retail_price"], 2)
            subtotal += line_total
            
            order_items.append({
                "item_id": f"ITEM-{line_item_counter:07d}",
                "order_id": order_id,
                "product_id": p["product_id"],
                "quantity": qty,
                "unit_price": p["retail_price"],
                "line_total": line_total
            })
            line_item_counter += 1
            
        discount_pct = random.choices([0.0, 0.05, 0.10, 0.15, 0.20, 0.30], weights=[0.60, 0.15, 0.12, 0.08, 0.04, 0.01])[0]
        
        # Anomaly: extreme discount (> 100%)
        if random.random() < 0.001:
            discount_pct = 1.50
            
        discount_amt = round(subtotal * discount_pct, 2)
        shipping_fee = 0.0 if subtotal > 150.0 else 9.99
        gross_total = round(subtotal - discount_amt + shipping_fee, 2)
        
        # Date string formatting variations (real-world messy date inputs)
        if random.random() < 0.03:
            order_date_str = order_timestamp.strftime("%d/%m/%Y %H:%M") # UK format
        elif random.random() < 0.02:
            order_date_str = order_timestamp.strftime("%m-%d-%Y %I:%M %p") # US dash format
        else:
            order_date_str = order_timestamp.strftime("%Y-%m-%d %H:%M:%S") # ISO standard
            
        order_status = random.choices(
            ["Completed", "Processing", "Cancelled", "Refunded"],
            weights=[0.88, 0.04, 0.05, 0.03]
        )[0]
        
        orders.append({
            "order_id": order_id,
            "customer_id": cust_id,
            "order_date": order_date_str,
            "sales_channel": channel,
            "subtotal": subtotal,
            "discount_amount": discount_amt,
            "shipping_fee": shipping_fee,
            "total_amount": gross_total,
            "order_status": order_status
        })
        
        # Payments simulation
        pay_method = random.choice(["Credit Card", "PayPal", "Apple Pay", "Stripe Checkout", "Bank Wire"])
        pay_status = "Captured"
        if order_status == "Cancelled":
            pay_status = random.choice(["Failed", "Captured"])
        elif order_status == "Refunded":
            pay_status = "Refunded"
        elif random.random() < 0.035: # 3.5% random checkout failure
            pay_status = "Failed"
            
        gateway_fee = round(gross_total * 0.025 + 0.30, 2) if pay_status in ["Captured", "Refunded"] else 0.0
        
        payments.append({
            "payment_id": f"PAY-{payment_counter:07d}",
            "order_id": order_id,
            "payment_method": pay_method,
            "payment_status": pay_status,
            "amount": gross_total,
            "gateway_fee": gateway_fee,
            "processed_at": (order_timestamp + datetime.timedelta(seconds=random.randint(5, 300))).strftime("%Y-%m-%d %H:%M:%S")
        })
        payment_counter += 1
        
        # Returns simulation (approx 4.5% of completed orders)
        if order_status == "Refunded" or (order_status == "Completed" and random.random() < 0.045):
            return_reasons = ["Defective Item", "Wrong Size/Fit", "Item Not as Described", "Late Delivery", "Buyer Remorse"]
            returns.append({
                "return_id": f"RET-{return_counter:05d}",
                "order_id": order_id,
                "return_date": (order_timestamp + datetime.timedelta(days=random.randint(2, 14))).strftime("%Y-%m-%d"),
                "reason": random.choice(return_reasons),
                "refunded_amount": gross_total,
                "restock_status": random.choice(["Restocked", "Damaged_Scrapped", "Pending Inspection"])
            })
            return_counter += 1

    orders_df = pd.DataFrame(orders)
    # Inject 15 duplicate orders to simulate accidental double-clicks from web gateway
    duplicate_orders = orders_df.sample(n=15, random_state=42)
    orders_df = pd.concat([orders_df, duplicate_orders], ignore_index=True)
    
    return orders_df, pd.DataFrame(order_items), pd.DataFrame(payments), pd.DataFrame(returns)

def main():
    print("[*] Generating high-fidelity Enterprise Omnichannel dataset...")
    cust_df = generate_customers(n=1600)
    prod_df = generate_products(n=85)
    orders_df, items_df, payments_df, returns_df = generate_orders_and_items(cust_df, prod_df, n_orders=12000)
    
    # Save raw CSVs
    cust_df.to_csv(RAW_DATA_DIR / "raw_customers.csv", index=False)
    prod_df.to_csv(RAW_DATA_DIR / "raw_products.csv", index=False)
    orders_df.to_csv(RAW_DATA_DIR / "raw_orders.csv", index=False)
    items_df.to_csv(RAW_DATA_DIR / "raw_order_items.csv", index=False)
    payments_df.to_csv(RAW_DATA_DIR / "raw_payments.csv", index=False)
    returns_df.to_csv(RAW_DATA_DIR / "raw_returns.csv", index=False)
    
    print(f"Generated raw_customers.csv: {len(cust_df)} records")
    print(f"Generated raw_products.csv: {len(prod_df)} records")
    print(f"Generated raw_orders.csv: {len(orders_df)} records")
    print(f"Generated raw_order_items.csv: {len(items_df)} records")
    print(f"Generated raw_payments.csv: {len(payments_df)} records")
    print(f"Generated raw_returns.csv: {len(returns_df)} records")
    print("[✓] Raw datasets created successfully with realistic business anomalies.")

if __name__ == "__main__":
    main()
