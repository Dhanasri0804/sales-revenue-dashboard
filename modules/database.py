# modules/database.py
# Creates the SQLite tables, imports data, and reads data back.

from datetime import datetime

import pandas as pd
from sqlalchemy import create_engine, event, text

import config

# The engine is the connection to database.db
engine = create_engine(config.DATABASE_URI)


# SQLite ignores foreign keys unless we switch them on for each connection.
@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS customers (
        Customer_ID   TEXT PRIMARY KEY,
        Customer_Name TEXT,
        Region        TEXT,
        City          TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS products (
        Product_ID   TEXT PRIMARY KEY,
        Product_Name TEXT,
        Category     TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS orders (
        Order_ID       TEXT PRIMARY KEY,
        Order_Date     TEXT,
        Customer_ID    TEXT,
        Payment_Method TEXT,
        Order_Status   TEXT,
        FOREIGN KEY (Customer_ID) REFERENCES customers (Customer_ID)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS order_items (
        Item_ID    INTEGER PRIMARY KEY AUTOINCREMENT,
        Order_ID   TEXT,
        Product_ID TEXT,
        Quantity   INTEGER,
        Unit_Price REAL,
        Discount   REAL,
        Revenue    REAL,
        Cost       REAL,
        Profit     REAL,
        UNIQUE (Order_ID, Product_ID),
        FOREIGN KEY (Order_ID)   REFERENCES orders (Order_ID),
        FOREIGN KEY (Product_ID) REFERENCES products (Product_ID)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sales_transactions (
        Transaction_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        Order_ID       TEXT,
        Order_Date     TEXT,
        Customer_ID    TEXT,
        Customer_Name  TEXT,
        Product_ID     TEXT,
        Product_Name   TEXT,
        Category       TEXT,
        Quantity       INTEGER,
        Unit_Price     REAL,
        Discount       REAL,
        Revenue        REAL,
        Cost           REAL,
        Profit         REAL,
        Region         TEXT,
        City           TEXT,
        Payment_Method TEXT,
        Order_Status   TEXT,
        UNIQUE (Order_ID, Product_ID)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS import_log (
        Log_ID        INTEGER PRIMARY KEY AUTOINCREMENT,
        Source_Name   TEXT,
        Rows_In_File  INTEGER,
        Rows_Added    INTEGER,
        Rows_Skipped  INTEGER,
        Imported_At   TEXT
    )
    """,
]

REQUIRED_COLUMNS = [
    "Order_ID", "Order_Date", "Customer_ID", "Customer_Name", "Product_ID",
    "Product_Name", "Category", "Quantity", "Unit_Price", "Discount",
    "Revenue", "Cost", "Profit", "Region", "City", "Payment_Method",
    "Order_Status",
]


def init_db():
    """Create all tables if they do not exist yet."""
    with engine.begin() as conn:
        for statement in SCHEMA_STATEMENTS:
            conn.execute(text(statement))


def _to_records(df, columns, unique_on):
    """Turn selected DataFrame columns into a list of dictionaries."""
    part = df[columns].drop_duplicates(subset=unique_on)
    part = part.astype(object).where(pd.notnull(part), None)
    return part.to_dict("records")


def import_dataframe(df, source_name="upload"):
    """
    Save a cleaned DataFrame into all tables.
    Rows whose (Order_ID, Product_ID) already exist are skipped,
    so uploading the same file twice never creates duplicates.
    Returns a dictionary with the counts.
    """
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))

    df = df[REQUIRED_COLUMNS].copy()
    df["Order_Date"] = pd.to_datetime(df["Order_Date"]).dt.strftime("%Y-%m-%d")

    init_db()
    with engine.begin() as conn:
        before = conn.execute(
            text("SELECT COUNT(*) FROM sales_transactions")).scalar()

        conn.execute(text(
            "INSERT OR IGNORE INTO customers VALUES "
            "(:Customer_ID, :Customer_Name, :Region, :City)"),
            _to_records(df, ["Customer_ID", "Customer_Name", "Region", "City"],
                        ["Customer_ID"]))

        conn.execute(text(
            "INSERT OR IGNORE INTO products VALUES "
            "(:Product_ID, :Product_Name, :Category)"),
            _to_records(df, ["Product_ID", "Product_Name", "Category"],
                        ["Product_ID"]))

        conn.execute(text(
            "INSERT OR IGNORE INTO orders VALUES "
            "(:Order_ID, :Order_Date, :Customer_ID, :Payment_Method, "
            ":Order_Status)"),
            _to_records(df, ["Order_ID", "Order_Date", "Customer_ID",
                             "Payment_Method", "Order_Status"], ["Order_ID"]))

        conn.execute(text(
            "INSERT OR IGNORE INTO order_items "
            "(Order_ID, Product_ID, Quantity, Unit_Price, Discount, "
            "Revenue, Cost, Profit) VALUES "
            "(:Order_ID, :Product_ID, :Quantity, :Unit_Price, :Discount, "
            ":Revenue, :Cost, :Profit)"),
            _to_records(df, ["Order_ID", "Product_ID", "Quantity",
                             "Unit_Price", "Discount", "Revenue", "Cost",
                             "Profit"], ["Order_ID", "Product_ID"]))

        conn.execute(text(
            "INSERT OR IGNORE INTO sales_transactions "
            "(Order_ID, Order_Date, Customer_ID, Customer_Name, Product_ID, "
            "Product_Name, Category, Quantity, Unit_Price, Discount, Revenue, "
            "Cost, Profit, Region, City, Payment_Method, Order_Status) VALUES "
            "(:Order_ID, :Order_Date, :Customer_ID, :Customer_Name, "
            ":Product_ID, :Product_Name, :Category, :Quantity, :Unit_Price, "
            ":Discount, :Revenue, :Cost, :Profit, :Region, :City, "
            ":Payment_Method, :Order_Status)"),
            _to_records(df, REQUIRED_COLUMNS, ["Order_ID", "Product_ID"]))

        after = conn.execute(
            text("SELECT COUNT(*) FROM sales_transactions")).scalar()

        added = after - before
        skipped = len(df) - added

        conn.execute(text(
            "INSERT INTO import_log "
            "(Source_Name, Rows_In_File, Rows_Added, Rows_Skipped, Imported_At)"
            " VALUES (:s, :r, :a, :k, :t)"),
            {"s": source_name, "r": len(df), "a": added, "k": skipped,
             "t": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})

    return {"rows_in_file": len(df), "rows_added": added,
            "rows_skipped": skipped}


def load_sales_data():
    """Read the flat sales table into a pandas DataFrame for analysis."""
    init_db()
    df = pd.read_sql(
        "SELECT Order_ID, Order_Date, Customer_ID, Customer_Name, Product_ID,"
        " Product_Name, Category, Quantity, Unit_Price, Discount, Revenue,"
        " Cost, Profit, Region, City, Payment_Method, Order_Status"
        " FROM sales_transactions", engine)
    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    return df


def get_last_refresh():
    """Date and time of the latest import, or None if nothing imported."""
    init_db()
    with engine.connect() as conn:
        return conn.execute(
            text("SELECT MAX(Imported_At) FROM import_log")).scalar()


def clear_all_data():
    """Delete all rows (used by the Settings page later)."""
    with engine.begin() as conn:
        for table in ["order_items", "orders", "sales_transactions",
                      "products", "customers", "import_log"]:
            conn.execute(text(f"DELETE FROM {table}"))