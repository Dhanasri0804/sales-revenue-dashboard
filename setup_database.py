# setup_database.py
# Creates database.db and loads data/sample_sales.csv into it.

import pandas as pd
from sqlalchemy import text

import config
from modules import database

database.init_db()

df = pd.read_csv(config.SAMPLE_CSV)
result = database.import_dataframe(df, source_name="sample_sales.csv")
print("Import result:", result)

data = database.load_sales_data()
print("Rows loaded back:", len(data))
print("Unique orders   :", data["Order_ID"].nunique())
print("Total revenue   :", round(data["Revenue"].sum(), 2))
print("Total profit    :", round(data["Profit"].sum(), 2))
print("Last refresh    :", database.get_last_refresh())

# A SQL JOIN across three tables: revenue by category
query = """
SELECT p.Category, ROUND(SUM(oi.Revenue), 2) AS Total_Revenue
FROM order_items oi
JOIN products p ON p.Product_ID = oi.Product_ID
GROUP BY p.Category
ORDER BY Total_Revenue DESC
"""
with database.engine.connect() as conn:
    print("\nRevenue by category:")
    for row in conn.execute(text(query)):
        print(" ", row[0], row[1])