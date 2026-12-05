"""Seed Data Generator for Analytics AI POC.

Generates realistic, deterministic e-commerce sample data into DuckDB:
- customers: Customer profiles, segments (Consumer, Corporate, Small Business), and regions.
- products: Catalog with categories (Electronics, Apparel, Home & Kitchen, Books), costs, prices.
- orders: Orders spanning 2023-2024 with status (completed, cancelled, returned).
- order_items: Line-item facts with quantities, prices, and discounts.
"""

import random
from datetime import date, timedelta
from pathlib import Path

import duckdb

from analytics_ai.config import settings
from analytics_ai.data.db import get_connection


def create_schema(conn: duckdb.DuckDBPyConnection) -> None:
    """Creates the analytical tables in DuckDB."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY,
            first_name VARCHAR NOT NULL,
            last_name VARCHAR NOT NULL,
            email VARCHAR NOT NULL UNIQUE,
            segment VARCHAR NOT NULL,          -- 'Consumer', 'Corporate', 'Small Business'
            region VARCHAR NOT NULL,           -- 'North America', 'Europe', 'Asia Pacific', 'Latin America'
            signup_date DATE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY,
            product_name VARCHAR NOT NULL,
            category VARCHAR NOT NULL,         -- 'Electronics', 'Apparel', 'Home & Kitchen', 'Books'
            subcategory VARCHAR NOT NULL,
            unit_cost DECIMAL(10, 2) NOT NULL,
            unit_price DECIMAL(10, 2) NOT NULL
        );

        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
            order_date DATE NOT NULL,
            status VARCHAR NOT NULL,           -- 'completed', 'cancelled', 'returned'
            payment_method VARCHAR NOT NULL    -- 'credit_card', 'paypal', 'bank_transfer'
        );

        CREATE TABLE IF NOT EXISTS order_items (
            order_item_id INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL REFERENCES orders(order_id),
            product_id INTEGER NOT NULL REFERENCES products(product_id),
            quantity INTEGER NOT NULL,
            unit_price DECIMAL(10, 2) NOT NULL,
            discount_pct DECIMAL(5, 2) NOT NULL DEFAULT 0.00
        );
    """)


def seed_database(db_path: Path | str | None = None, num_customers: int = 100, num_orders: int = 1000) -> None:
    """Populates the database with deterministic sample data."""
    # Use deterministic seed for reproducibility
    rng = random.Random(42)

    conn = get_connection(db_path=db_path, read_only=False)

    try:
        # Reset tables for clean idempotence
        conn.execute("DROP TABLE IF EXISTS order_items;")
        conn.execute("DROP TABLE IF EXISTS orders;")
        conn.execute("DROP TABLE IF EXISTS products;")
        conn.execute("DROP TABLE IF EXISTS customers;")

        create_schema(conn)

        # 1. Seed Customers
        first_names = ["Alex", "Jordan", "Taylor", "Morgan", "Sam", "Chris", "Pat", "Riley", "Casey", "Avery",
                       "Cameron", "Dakota", "Jamie", "Logan", "Reese", "Quinn", "Kendall", "Skyler", "Peyton", "Rowan"]
        last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Garcia", "Rodriguez", "Wilson",
                      "Martinez", "Anderson", "Taylor", "Thomas", "Hernandez", "Moore", "Martin", "Jackson", "Thompson", "White"]
        segments = ["Consumer", "Corporate", "Small Business"]
        regions = ["North America", "Europe", "Asia Pacific", "Latin America"]

        customers_data = []
        base_signup_date = date(2022, 1, 1)

        for cid in range(1, num_customers + 1):
            fn = rng.choice(first_names)
            ln = rng.choice(last_names)
            email = f"{fn.lower()}.{ln.lower()}{cid}@example.com"
            segment = rng.choice(segments)
            region = rng.choice(regions)
            signup_date = base_signup_date + timedelta(days=rng.randint(0, 700))
            customers_data.append((cid, fn, ln, email, segment, region, signup_date))

        conn.executemany(
            "INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?, ?)",
            customers_data,
        )

        # 2. Seed Products
        catalog = [
            ("Electronics", "Smartphones", [("Pro Phone 15", 400.0, 799.0), ("Lite Phone X", 200.0, 399.0)]),
            ("Electronics", "Laptops", [("UltraBook Pro", 700.0, 1299.0), ("DevStation 16", 1100.0, 1899.0)]),
            ("Electronics", "Accessories", [("Wireless Mouse", 15.0, 39.99), ("Noise-Canceling Headphones", 80.0, 199.99)]),
            ("Apparel", "Footwear", [("Running Pro Shoes", 35.0, 89.99), ("Casual Sneakers", 25.0, 59.99)]),
            ("Apparel", "Outerwear", [("Down Winter Jacket", 60.0, 149.99), ("Rain Shell Jacket", 40.0, 99.99)]),
            ("Home & Kitchen", "Appliances", [("Espresso Maker", 120.0, 249.99), ("Air Fryer Deluxe", 50.0, 119.99)]),
            ("Home & Kitchen", "Cookware", [("Cast Iron Skillet", 20.0, 49.99), ("Chef Knife Set", 45.0, 99.99)]),
            ("Books", "Technology", [("Designing Data-Intensive Apps", 22.0, 49.99), ("Python for Data Analysis", 20.0, 44.99)]),
            ("Books", "Business", [("The Lean Startup", 12.0, 27.99), ("Zero to One", 11.0, 24.99)]),
        ]

        products_data = []
        pid = 1
        for cat, subcat, items in catalog:
            for pname, cost, price in items:
                products_data.append((pid, pname, cat, subcat, cost, price))
                pid += 1

        conn.executemany(
            "INSERT INTO products VALUES (?, ?, ?, ?, ?, ?)",
            products_data,
        )

        # 3. Seed Orders & Order Items
        order_statuses = ["completed", "completed", "completed", "completed", "cancelled", "returned"]
        payment_methods = ["credit_card", "credit_card", "paypal", "bank_transfer"]
        base_order_date = date(2023, 1, 1)

        orders_data = []
        order_items_data = []
        item_id = 1

        for oid in range(1, num_orders + 1):
            cid = rng.randint(1, num_customers)
            order_date = base_order_date + timedelta(days=rng.randint(0, 720))
            status = rng.choice(order_statuses)
            pay_method = rng.choice(payment_methods)
            orders_data.append((oid, cid, order_date, status, pay_method))

            # Each order has 1 to 4 items
            num_items = rng.randint(1, 4)
            chosen_products = rng.sample(products_data, k=num_items)

            for prod in chosen_products:
                prod_id = prod[0]
                unit_price = prod[5]
                quantity = rng.randint(1, 3)
                # 20% chance of a discount
                discount = round(rng.choice([0.05, 0.10, 0.15, 0.20]), 2) if rng.random() < 0.20 else 0.00
                order_items_data.append((item_id, oid, prod_id, quantity, unit_price, discount))
                item_id += 1

        conn.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
            orders_data,
        )

        conn.executemany(
            "INSERT INTO order_items VALUES (?, ?, ?, ?, ?, ?)",
            order_items_data,
        )

    finally:
        conn.close()


def print_summary(db_path: Path | str | None = None) -> None:
    """Prints a quick summary of the seeded database."""
    conn = get_connection(db_path=db_path, read_only=True)
    try:
        tables = ["customers", "products", "orders", "order_items"]
        print("\n=== DuckDB Analytical Database Seeded Successfully ===")
        for table in tables:
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
            count = 0 if count is None else count[0]
            print(f"• {table:12} : {count:6d} rows")

        # Sample query to prove analytics work
        rev_query = """
            SELECT
                p.category,
                COUNT(DISTINCT o.order_id) as total_orders,
                ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) as net_revenue
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            JOIN products p ON oi.product_id = p.product_id
            WHERE o.status = 'completed'
            GROUP BY p.category
            ORDER BY net_revenue DESC
        """
        print("\n=== Sample Metric: Net Revenue by Category (Completed Orders) ===")
        results = conn.execute(rev_query).fetchall()
        for cat, orders, rev in results:
            print(f"• {cat:15} | Orders: {orders:4d} | Net Revenue: ${rev:,.2f}")
        print("========================================================\n")
    finally:
        conn.close()


if __name__ == "__main__":
    db_target = settings.get_absolute_duckdb_path()
    print(f"Seeding DuckDB at: {db_target}")
    seed_database()
    print_summary()
