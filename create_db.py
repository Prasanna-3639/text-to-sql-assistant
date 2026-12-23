import random
import sqlite3
from datetime import date, timedelta

random.seed(42)  # same sample data on every run

conn = sqlite3.connect("store.db")
cur = conn.cursor()

# 1. Create the tables (old ones are removed first, so you can re-run this)
cur.executescript("""
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS products;

CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price INTEGER NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL,
    order_date TEXT NOT NULL
);
""")

# 2. Add sample data
names = ["Asha", "Ravi", "Priya", "Kiran", "Sneha",
         "Arjun", "Divya", "Rahul", "Meena", "Vikram"]
cities = ["Hyderabad", "Nalgonda", "Warangal", "Bengaluru"]
for name in names:
    cur.execute("INSERT INTO customers (name, city) VALUES (?, ?)",
                (name, random.choice(cities)))

products = [
    ("Laptop", "Electronics", 55000),
    ("Phone", "Electronics", 18000),
    ("Headphones", "Electronics", 2000),
    ("Notebook", "Stationery", 60),
    ("Pen Set", "Stationery", 150),
    ("Backpack", "Fashion", 1200),
    ("Shoes", "Fashion", 2500),
    ("Water Bottle", "Home", 400),
]
cur.executemany("INSERT INTO products (name, category, price) VALUES (?, ?, ?)",
                products)

for _ in range(100):
    day = date.today() - timedelta(days=random.randint(0, 90))
    cur.execute(
        "INSERT INTO orders (customer_id, product_id, quantity, order_date) "
        "VALUES (?, ?, ?, ?)",
        (random.randint(1, len(names)), random.randint(1, len(products)),
         random.randint(1, 3), day.isoformat()),
    )
conn.commit()

# 3. Check that it worked
print("Top 3 products by quantity sold:")
for row in cur.execute("""
    SELECT p.name, SUM(o.quantity) AS sold
    FROM orders o JOIN products p ON p.id = o.product_id
    GROUP BY p.id ORDER BY sold DESC LIMIT 3
"""):
    print(row)

conn.close()
