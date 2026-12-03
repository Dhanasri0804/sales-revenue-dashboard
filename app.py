import streamlit as st
import pandas as pd
from modules import database

st.set_page_config(
    page_title="Sales Revenue Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Sales Revenue Dashboard")
st.caption("Sales performance and business analytics")

# Connect to database
database.init_db()
engine = database.engine

# Load database tables
@st.cache_data(ttl=60)
def load_data():
    with engine.connect() as conn:
        orders = pd.read_sql("SELECT * FROM orders", conn)
        items = pd.read_sql("SELECT * FROM order_items", conn)
        products = pd.read_sql("SELECT * FROM products", conn)
        customers = pd.read_sql("SELECT * FROM customers", conn)

    return orders, items, products, customers

try:
    orders, items, products, customers = load_data()

    # Merge order items with products
    df = items.merge(
        products,
        on="Product_ID",
        how="left",
        suffixes=("", "_product")
    )

    # Add order information
    if "Order_ID" in orders.columns:
        df = df.merge(
            orders,
            on="Order_ID",
            how="left",
            suffixes=("", "_order")
        )

    # Add customer information
    customer_key = next(
        (c for c in ["Customer_ID", "customer_id"]
         if c in df.columns and c in customers.columns),
        None
    )

    if customer_key:
        df = df.merge(
            customers,
            on=customer_key,
            how="left",
            suffixes=("", "_customer")
        )

    # Identify important columns
    revenue_col = next(
        (c for c in ["Revenue", "Total_Revenue", "Sales"]
         if c in df.columns),
        None
    )

    profit_col = next(
        (c for c in ["Profit", "Total_Profit"]
         if c in df.columns),
        None
    )

    category_col = next(
        (c for c in ["Category", "Product_Category"]
         if c in df.columns),
        None
    )

    if revenue_col is None:
        st.error("Revenue column not found in order_items.")
        st.write("Available columns:", list(df.columns))
        st.stop()

    df[revenue_col] = pd.to_numeric(
        df[revenue_col], errors="coerce"
    ).fillna(0)

    # Sidebar filters
    st.sidebar.header("Dashboard Filters")

    if category_col:
        categories = sorted(
            df[category_col].dropna().unique().tolist()
        )
        selected_categories = st.sidebar.multiselect(
            "Select Category",
            categories,
            default=categories
        )
        df = df[df[category_col].isin(selected_categories)]

    # KPI calculations
    total_revenue = df[revenue_col].sum()

    total_profit = (
        pd.to_numeric(df[profit_col], errors="coerce").sum()
        if profit_col else 0
    )

    order_col = next(
        (c for c in ["Order_ID", "order_id"]
         if c in df.columns),
        None
    )

    total_orders = (
        df[order_col].nunique()
        if order_col else len(df)
    )

    total_products = (
        df["Product_ID"].nunique()
        if "Product_ID" in df.columns else 0
    )

    # KPI cards
    st.subheader("Business Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Revenue", f"{total_revenue:,.2f}")
    c2.metric("Total Profit", f"{total_profit:,.2f}")
    c3.metric("Total Orders", f"{total_orders:,}")
    c4.metric("Products Sold", f"{total_products:,}")

    st.divider()

    # Revenue by category
    if category_col:
        st.subheader("Revenue by Category")

        category_sales = (
            df.groupby(category_col)[revenue_col]
            .sum()
            .sort_values(ascending=False)
        )

        st.bar_chart(category_sales)

    # Revenue by region
    region_col = next(
        (c for c in ["Region", "State", "Country"]
         if c in df.columns),
        None
    )

    if region_col:
        st.subheader("Revenue by Region")

        region_sales = (
            df.groupby(region_col)[revenue_col]
            .sum()
            .sort_values(ascending=False)
        )

        st.bar_chart(region_sales)

    # Monthly sales trend
    date_col = next(
        (c for c in ["Order_Date", "Date", "OrderDate"]
         if c in df.columns),
        None
    )

    if date_col:
        st.subheader("Monthly Sales Trend")

        df[date_col] = pd.to_datetime(
            df[date_col], errors="coerce"
        )

        monthly = (
            df.dropna(subset=[date_col])
            .set_index(date_col)
            .resample("ME")[revenue_col]
            .sum()
        )

        st.line_chart(monthly)

    # Detailed data
    st.divider()
    st.subheader("Sales Transaction Details")

    st.dataframe(df, use_container_width=True)

    # Download report
    csv = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "📥 Download Sales Report",
        csv,
        "sales_report.csv",
        "text/csv"
    )

except Exception as e:
    st.error("Unable to load the dashboard.")
    st.exception(e)