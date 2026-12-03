# generate_sample_data.py
# Creates data/sample_sales.csv with 600+ realistic sales rows.

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)   # fixed seed = same data every time
TARGET_ROWS = 600

# (Product_ID, Product_Name, Category, Unit_Price, Cost as share of price)
products = [
    ("P101", "Laptop",           "Electronics", 55000, 0.72),
    ("P102", "Smartphone",       "Electronics", 25000, 0.75),
    ("P103", "Headphones",       "Electronics",  3000, 0.55),
    ("P104", "Smart Watch",      "Electronics",  8000, 0.65),
    ("P201", "Office Chair",     "Furniture",    7500, 0.60),
    ("P202", "Study Desk",       "Furniture",   12000, 0.62),
    ("P203", "Bookshelf",        "Furniture",    6000, 0.58),
    ("P301", "Notebook Pack",    "Stationery",    250, 0.45),
    ("P302", "Pen Set",          "Stationery",    400, 0.40),
    ("P303", "Printer Paper",    "Stationery",    550, 0.70),
    ("P401", "Running Shoes",    "Fashion",      4500, 0.55),
    ("P402", "Backpack",         "Fashion",      2200, 0.50),
    ("P403", "Jacket",           "Fashion",      3800, 0.52),
    ("P501", "Mixer Grinder",    "Appliances",   5200, 0.68),
    ("P502", "Air Fryer",        "Appliances",   7000, 0.66),
    ("P503", "Water Purifier",   "Appliances",  14000, 0.70),
]

regions = {
    "North": ["Delhi", "Chandigarh", "Jaipur"],
    "South": ["Chennai", "Bengaluru", "Hyderabad"],
    "East":  ["Kolkata", "Bhubaneswar", "Patna"],
    "West":  ["Mumbai", "Pune", "Ahmedabad"],
}

first_names = ["Aarav", "Diya", "Rohan", "Sneha", "Kabir",
               "Meera", "Arjun", "Isha", "Vikram", "Priya"]
last_names = ["Sharma", "Reddy", "Patel", "Das", "Iyer", "Singh"]

# Build 60 customers, each living in one fixed region/city
customers = []
cid = 1
for first in first_names:
    for last in last_names:
        region = list(regions.keys())[rng.integers(len(regions))]
        city = regions[region][rng.integers(3)]
        customers.append((f"C{cid:03d}", f"{first} {last}", region, city))
        cid += 1

payment_methods = ["UPI", "Credit Card", "Debit Card", "Cash", "Net Banking"]
statuses = ["Completed", "Returned", "Cancelled"]

# Dates: sales grow over time, with a festive bump in Oct-Dec
dates = pd.date_range("2024-01-01", "2025-12-31")
weights = np.linspace(1.0, 1.4, len(dates))
weights = weights * np.where(dates.month.isin([10, 11, 12]), 1.4, 1.0)
weights = weights / weights.sum()

rows = []
order_num = 10000
while len(rows) < TARGET_ROWS:
    order_num += 1
    order_id = f"ORD-{order_num}"
    order_date = dates[rng.choice(len(dates), p=weights)]
    cust = customers[rng.integers(len(customers))]
    payment = payment_methods[rng.integers(len(payment_methods))]
    status = statuses[rng.choice(3, p=[0.85, 0.08, 0.07])]

    # One order can contain 1 to 3 different products (several rows)
    n_items = int(rng.choice([1, 2, 3], p=[0.7, 0.2, 0.1]))
    chosen = rng.choice(len(products), size=n_items, replace=False)

    for i in chosen:
        pid, pname, category, base_price, cost_ratio = products[i]
        quantity = int(rng.integers(1, 6))
        unit_price = round(base_price * rng.uniform(0.95, 1.05), 2)
        discount = float(rng.choice([0, 0.05, 0.10, 0.15, 0.20],
                                    p=[0.4, 0.25, 0.2, 0.1, 0.05]))

        revenue = round(quantity * unit_price * (1 - discount), 2)
        cost = round(quantity * base_price * cost_ratio, 2)
        profit = round(revenue - cost, 2)

        rows.append({
            "Order_ID": order_id,
            "Order_Date": order_date.strftime("%Y-%m-%d"),
            "Customer_ID": cust[0],
            "Customer_Name": cust[1],
            "Product_ID": pid,
            "Product_Name": pname,
            "Category": category,
            "Quantity": quantity,
            "Unit_Price": unit_price,
            "Discount": discount,
            "Revenue": revenue,
            "Cost": cost,
            "Profit": profit,
            "Region": cust[2],
            "City": cust[3],
            "Payment_Method": payment,
            "Order_Status": status,
        })

df = pd.DataFrame(rows).sort_values("Order_Date").reset_index(drop=True)
df.to_csv("data/sample_sales.csv", index=False)

print("File created: data/sample_sales.csv")
print("Rows:", len(df))
print("Unique orders:", df["Order_ID"].nunique())
print("Unique customers:", df["Customer_ID"].nunique())
print("Date range:", df["Order_Date"].min(), "to", df["Order_Date"].max())
print("Total revenue:", round(df["Revenue"].sum(), 2))
print("Total profit:", round(df["Profit"].sum(), 2))