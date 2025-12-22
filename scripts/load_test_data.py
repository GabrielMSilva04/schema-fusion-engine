#!/usr/bin/env python3
"""
Load comprehensive demo data into multiple databases for SchemaFusion demonstrations.

This script populates PostgreSQL, MySQL, and MongoDB with realistic e-commerce datasets
that showcase schema matching, fusion views, and data federation capabilities.

Run with: LOAD_TEST_DATA=true docker compose --profile test-data up test-data-loader
"""

import json
import logging
import os
import random
import sys
import time
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Sample data for realistic generation
FIRST_NAMES = [
    "Emma",
    "Liam",
    "Olivia",
    "Noah",
    "Ava",
    "Ethan",
    "Sophia",
    "Mason",
    "Isabella",
    "William",
    "Mia",
    "James",
    "Charlotte",
    "Benjamin",
    "Amelia",
    "Lucas",
    "Harper",
    "Henry",
    "Evelyn",
    "Alexander",
]
LAST_NAMES = [
    "Smith",
    "Johnson",
    "Williams",
    "Brown",
    "Jones",
    "Garcia",
    "Miller",
    "Davis",
    "Rodriguez",
    "Martinez",
]
COUNTRIES = [
    "USA",
    "Canada",
    "UK",
    "Germany",
    "France",
    "Spain",
    "Italy",
    "Australia",
    "Japan",
    "Brazil",
]
CITIES = {
    "USA": ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix"],
    "Canada": ["Toronto", "Vancouver", "Montreal", "Calgary", "Ottawa"],
    "UK": ["London", "Manchester", "Birmingham", "Leeds", "Glasgow"],
    "Germany": ["Berlin", "Munich", "Hamburg", "Frankfurt", "Cologne"],
    "France": ["Paris", "Lyon", "Marseille", "Toulouse", "Nice"],
}

PRODUCT_CATEGORIES = [
    "Electronics",
    "Clothing",
    "Home & Garden",
    "Sports",
    "Books",
    "Toys",
    "Beauty",
    "Food",
]
PRODUCT_NAMES = {
    "Electronics": [
        "Laptop Pro 15",
        "Wireless Mouse",
        "4K Monitor",
        "Mechanical Keyboard",
        "USB-C Hub",
        "Webcam HD",
    ],
    "Clothing": [
        "Cotton T-Shirt",
        "Denim Jeans",
        "Winter Jacket",
        "Running Shoes",
        "Baseball Cap",
        "Wool Sweater",
    ],
    "Home & Garden": [
        "Office Chair",
        "Desk Lamp",
        "Coffee Maker",
        "Vacuum Cleaner",
        "Plant Pot",
        "Wall Clock",
    ],
    "Sports": [
        "Yoga Mat",
        "Dumbbells Set",
        "Tennis Racket",
        "Basketball",
        "Resistance Bands",
        "Water Bottle",
    ],
    "Books": [
        "Python Programming",
        "Data Science Guide",
        "Fiction Novel",
        "Cookbook",
        "History Book",
        "Biography",
    ],
    "Toys": ["LEGO Set", "Board Game", "Puzzle 1000pc", "Action Figure", "Doll House", "RC Car"],
}

PAYMENT_METHODS = ["credit_card", "debit_card", "paypal", "apple_pay", "google_pay"]
ORDER_STATUSES = ["pending", "processing", "shipped", "delivered", "cancelled"]


def load_postgres_data():
    """Load comprehensive e-commerce data into PostgreSQL."""
    try:
        import psycopg2

        logger.info("Loading PostgreSQL demo data...")

        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            database=os.getenv("POSTGRES_DATABASE", "postgres"),
            user=os.getenv("POSTGRES_USER", "postgres"),
            password=os.getenv("POSTGRES_PASSWORD", "postgres"),
        )
        cur = conn.cursor()

        # Create customers table
        cur.execute("DROP TABLE IF EXISTS order_items CASCADE")
        cur.execute("DROP TABLE IF EXISTS orders CASCADE")
        cur.execute("DROP TABLE IF EXISTS reviews CASCADE")
        cur.execute("DROP TABLE IF EXISTS customers CASCADE")
        cur.execute("DROP TABLE IF EXISTS products CASCADE")

        cur.execute(
            """
            CREATE TABLE customers (
                customer_id SERIAL PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                full_name VARCHAR(255) NOT NULL,
                age INTEGER,
                country VARCHAR(100),
                city VARCHAR(100),
                signup_date DATE,
                is_premium BOOLEAN DEFAULT FALSE,
                total_spent DECIMAL(10, 2) DEFAULT 0
            )
        """
        )

        # Generate 100 customers
        customers = []
        for i in range(100):
            first_name = random.choice(FIRST_NAMES)
            last_name = random.choice(LAST_NAMES)
            country = random.choice(COUNTRIES)
            city = random.choice(CITIES.get(country, ["Unknown"]))
            customers.append(
                (
                    f"{first_name.lower()}.{last_name.lower()}{i}@email.com",
                    f"{first_name} {last_name}",
                    random.randint(18, 70),
                    country,
                    city,
                    (datetime.now() - timedelta(days=random.randint(1, 730))).strftime("%Y-%m-%d"),
                    random.choice([True, False]),
                    0,
                )
            )

        cur.executemany(
            "INSERT INTO customers (email, full_name, age, country, city, signup_date, is_premium, total_spent) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            customers,
        )

        # Create products table
        cur.execute(
            """
            CREATE TABLE products (
                product_id SERIAL PRIMARY KEY,
                product_name VARCHAR(255) NOT NULL,
                category VARCHAR(100),
                price DECIMAL(10, 2),
                stock_quantity INTEGER,
                rating DECIMAL(3, 2),
                description TEXT
            )
        """
        )

        # Generate 50 products
        products = []
        for category, names in PRODUCT_NAMES.items():
            for name in names:
                price = round(random.uniform(9.99, 999.99), 2)
                products.append(
                    (
                        name,
                        category,
                        price,
                        random.randint(0, 500),
                        round(random.uniform(3.0, 5.0), 2),
                        f"High-quality {name.lower()} from {category} category",
                    )
                )

        cur.executemany(
            "INSERT INTO products (product_name, category, price, stock_quantity, rating, description) VALUES (%s, %s, %s, %s, %s, %s)",
            products,
        )

        # Create orders table
        cur.execute(
            """
            CREATE TABLE orders (
                order_id SERIAL PRIMARY KEY,
                customer_id INTEGER REFERENCES customers(customer_id),
                order_date TIMESTAMP NOT NULL,
                total_amount DECIMAL(10, 2),
                status VARCHAR(50),
                shipping_address TEXT,
                payment_method VARCHAR(50)
            )
        """
        )

        # Generate 300 orders
        orders = []
        for i in range(300):
            customer_id = random.randint(1, 100)
            order_date = datetime.now() - timedelta(days=random.randint(1, 365))
            total = round(random.uniform(20, 500), 2)
            orders.append(
                (
                    customer_id,
                    order_date.strftime("%Y-%m-%d %H:%M:%S"),
                    total,
                    random.choice(ORDER_STATUSES),
                    f"{random.randint(100, 9999)} Main St, City",
                    random.choice(PAYMENT_METHODS),
                )
            )

        cur.executemany(
            "INSERT INTO orders (customer_id, order_date, total_amount, status, shipping_address, payment_method) VALUES (%s, %s, %s, %s, %s, %s)",
            orders,
        )

        # Create order_items table
        cur.execute(
            """
            CREATE TABLE order_items (
                item_id SERIAL PRIMARY KEY,
                order_id INTEGER REFERENCES orders(order_id),
                product_id INTEGER REFERENCES products(product_id),
                quantity INTEGER,
                unit_price DECIMAL(10, 2),
                subtotal DECIMAL(10, 2)
            )
        """
        )

        # Generate order items (1-3 items per order)
        order_items = []
        for order_id in range(1, 301):
            num_items = random.randint(1, 3)
            for _ in range(num_items):
                product_id = random.randint(1, len(products))
                quantity = random.randint(1, 5)
                unit_price = round(random.uniform(10, 200), 2)
                order_items.append(
                    (order_id, product_id, quantity, unit_price, round(quantity * unit_price, 2))
                )

        cur.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price, subtotal) VALUES (%s, %s, %s, %s, %s)",
            order_items,
        )

        # Create reviews table
        cur.execute(
            """
            CREATE TABLE reviews (
                review_id SERIAL PRIMARY KEY,
                product_id INTEGER REFERENCES products(product_id),
                customer_id INTEGER REFERENCES customers(customer_id),
                rating INTEGER CHECK (rating >= 1 AND rating <= 5),
                comment TEXT,
                review_date TIMESTAMP
            )
        """
        )

        # Generate 150 reviews
        review_comments = [
            "Excellent product, highly recommend!",
            "Good value for money.",
            "Not what I expected, but okay.",
            "Amazing quality!",
            "Could be better.",
            "Perfect for my needs.",
            "Disappointed with the quality.",
            "Great purchase!",
            "Average product.",
            "Outstanding!",
        ]

        reviews = []
        for _ in range(150):
            reviews.append(
                (
                    random.randint(1, len(products)),
                    random.randint(1, 100),
                    random.randint(1, 5),
                    random.choice(review_comments),
                    (datetime.now() - timedelta(days=random.randint(1, 365))).strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                )
            )

        cur.executemany(
            "INSERT INTO reviews (product_id, customer_id, rating, comment, review_date) VALUES (%s, %s, %s, %s, %s)",
            reviews,
        )

        conn.commit()
        cur.close()
        conn.close()

        logger.info("✓ PostgreSQL demo data loaded successfully")
        logger.info(f"  - Customers: {len(customers)}")
        logger.info(f"  - Products: {len(products)}")
        logger.info(f"  - Orders: {len(orders)}")
        logger.info(f"  - Order Items: {len(order_items)}")
        logger.info(f"  - Reviews: {len(reviews)}")
        return True

    except Exception as e:
        logger.error(f"Failed to load PostgreSQL data: {e}")
        return False


def load_mysql_data():
    """Load comprehensive user and transaction data into MySQL."""
    try:
        import pymysql  # type: ignore[import-untyped]

        logger.info("Loading MySQL demo data...")

        conn = pymysql.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user="root",
            password=os.getenv("MYSQL_ROOT_PASSWORD", "mysql"),
        )
        cur = conn.cursor()

        test_db = os.getenv("MYSQL_DATABASE", "testdb")
        cur.execute(f"CREATE DATABASE IF NOT EXISTS {test_db}")
        cur.execute(f"GRANT ALL PRIVILEGES ON {test_db}.* TO 'trino'@'%'")
        cur.execute("FLUSH PRIVILEGES")
        cur.execute(f"USE {test_db}")

        # Create users table
        cur.execute("DROP TABLE IF EXISTS user_activity")
        cur.execute("DROP TABLE IF EXISTS transactions")
        cur.execute("DROP TABLE IF EXISTS users")

        cur.execute(
            """
            CREATE TABLE users (
                user_id INT AUTO_INCREMENT PRIMARY KEY,
                email_address VARCHAR(255) UNIQUE NOT NULL,
                name VARCHAR(255) NOT NULL,
                birth_year INT,
                location VARCHAR(100),
                created_at DATETIME,
                account_type VARCHAR(50),
                loyalty_points INT DEFAULT 0
            )
        """
        )

        # Generate 80 users (some overlap with PostgreSQL customers)
        users = []
        for i in range(80):
            first_name = random.choice(FIRST_NAMES)
            last_name = random.choice(LAST_NAMES)
            users.append(
                (
                    f"{first_name.lower()}.{last_name.lower()}{i}@email.com",
                    f"{first_name} {last_name}",
                    random.randint(1950, 2005),
                    random.choice(COUNTRIES),
                    (datetime.now() - timedelta(days=random.randint(1, 730))).strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                    random.choice(["free", "premium", "enterprise"]),
                    random.randint(0, 10000),
                )
            )

        cur.executemany(
            "INSERT INTO users (email_address, name, birth_year, location, created_at, account_type, loyalty_points) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            users,
        )

        # Create transactions table
        cur.execute(
            """
            CREATE TABLE transactions (
                transaction_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                transaction_date DATETIME NOT NULL,
                amount DECIMAL(10, 2),
                payment_method VARCHAR(50),
                status VARCHAR(50),
                description TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """
        )

        # Generate 250 transactions
        transactions = []
        for _ in range(250):
            transactions.append(
                (
                    random.randint(1, 80),
                    (datetime.now() - timedelta(days=random.randint(1, 365))).strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                    round(random.uniform(10, 500), 2),
                    random.choice(PAYMENT_METHODS),
                    random.choice(["completed", "pending", "failed", "refunded"]),
                    f"Purchase transaction #{random.randint(1000, 9999)}",
                )
            )

        cur.executemany(
            "INSERT INTO transactions (user_id, transaction_date, amount, payment_method, status, description) VALUES (%s, %s, %s, %s, %s, %s)",
            transactions,
        )

        # Create user_activity table
        cur.execute(
            """
            CREATE TABLE user_activity (
                activity_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                activity_type VARCHAR(50),
                activity_date DATETIME,
                metadata JSON,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """
        )

        # Generate 200 user activities
        activities = []
        activity_types = ["login", "logout", "page_view", "search", "add_to_cart", "checkout"]
        for _ in range(200):
            metadata = json.dumps(
                {
                    "ip": f"192.168.{random.randint(1, 255)}.{random.randint(1, 255)}",
                    "device": random.choice(["desktop", "mobile", "tablet"]),
                    "browser": random.choice(["Chrome", "Firefox", "Safari", "Edge"]),
                }
            )
            activities.append(
                (
                    random.randint(1, 80),
                    random.choice(activity_types),
                    (datetime.now() - timedelta(days=random.randint(1, 30))).strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                    metadata,
                )
            )

        cur.executemany(
            "INSERT INTO user_activity (user_id, activity_type, activity_date, metadata) VALUES (%s, %s, %s, %s)",
            activities,
        )

        conn.commit()
        cur.close()
        conn.close()

        logger.info("✓ MySQL demo data loaded successfully")
        logger.info(f"  - Users: {len(users)}")
        logger.info(f"  - Transactions: {len(transactions)}")
        logger.info(f"  - User Activities: {len(activities)}")
        return True

    except Exception as e:
        logger.error(f"Failed to load MySQL data: {e}")
        return False


def load_mongo_data():
    """Load comprehensive document data into MongoDB."""
    try:
        from pymongo import MongoClient

        logger.info("Loading MongoDB demo data...")

        client = MongoClient(
            host=os.getenv("MONGO_HOST", "localhost"),
            port=int(os.getenv("MONGO_PORT", "27017")),
            username=os.getenv("MONGO_USER", "trino"),
            password=os.getenv("MONGO_PASSWORD", "trino"),
        )
        db = client[os.getenv("MONGO_DATABASE", "testdb")]

        # Create members collection
        members = db.members
        members.drop()

        member_docs = []
        for i in range(60):
            first_name = random.choice(FIRST_NAMES)
            last_name = random.choice(LAST_NAMES)
            country = random.choice(COUNTRIES)
            member_docs.append(
                {
                    "_id": f"member_{i + 1:03d}",
                    "email": f"{first_name.lower()}.{last_name.lower()}{i}@email.com",
                    "profile": {
                        "fullName": f"{first_name} {last_name}",
                        "age": random.randint(18, 70),
                        "country": country,
                        "city": random.choice(CITIES.get(country, ["Unknown"])),
                    },
                    "preferences": {
                        "newsletter": random.choice([True, False]),
                        "notifications": random.choice([True, False]),
                        "language": random.choice(["en", "es", "fr", "de"]),
                    },
                    "joinDate": datetime.now() - timedelta(days=random.randint(1, 730)),
                    "membershipLevel": random.choice(["bronze", "silver", "gold", "platinum"]),
                }
            )

        members.insert_many(member_docs)

        # Create events collection
        events = db.events
        events.drop()

        event_docs = []
        event_types = ["login", "purchase", "page_view", "search", "review", "wishlist_add"]
        for _ in range(300):
            event_type = random.choice(event_types)
            metadata = {
                "ip": f"192.168.{random.randint(1, 255)}.{random.randint(1, 255)}",
                "device": random.choice(["desktop", "mobile", "tablet"]),
            }

            if event_type == "purchase":
                metadata["amount"] = round(random.uniform(10, 500), 2)
                metadata["productId"] = f"prod_{random.randint(1, 50)}"
            elif event_type == "search":
                metadata["query"] = random.choice(["laptop", "shoes", "chair", "book", "toy"])
            elif event_type == "page_view":
                metadata["page"] = random.choice(["/products", "/cart", "/checkout", "/profile"])
                metadata["duration_seconds"] = random.randint(5, 300)

            event_docs.append(
                {
                    "userId": f"member_{random.randint(1, 60):03d}",
                    "eventType": event_type,
                    "timestamp": datetime.now() - timedelta(days=random.randint(1, 90)),
                    "metadata": metadata,
                }
            )

        events.insert_many(event_docs)

        # Create product_catalog collection
        product_catalog = db.product_catalog
        product_catalog.drop()

        catalog_docs = []
        for category, names in PRODUCT_NAMES.items():
            for name in names:
                catalog_docs.append(
                    {
                        "productId": f"prod_{len(catalog_docs) + 1}",
                        "name": name,
                        "category": category,
                        "price": round(random.uniform(9.99, 999.99), 2),
                        "inStock": random.choice([True, False]),
                        "specifications": {
                            "weight": f"{random.uniform(0.1, 10):.2f} kg",
                            "dimensions": f"{random.randint(10, 100)}x{random.randint(10, 100)}x{random.randint(10, 100)} cm",
                            "color": random.choice(["Black", "White", "Blue", "Red", "Gray"]),
                        },
                        "tags": random.sample(
                            ["popular", "new", "sale", "featured", "limited"],
                            k=random.randint(1, 3),
                        ),
                    }
                )

        product_catalog.insert_many(catalog_docs)

        client.close()

        logger.info("✓ MongoDB demo data loaded successfully")
        logger.info(f"  - Members: {len(member_docs)}")
        logger.info(f"  - Events: {len(event_docs)}")
        logger.info(f"  - Product Catalog: {len(catalog_docs)}")
        return True

    except Exception as e:
        logger.error(f"Failed to load MongoDB data: {e}")
        return False


def main():
    """Main function to load all demo data."""
    load_test_data = os.getenv("LOAD_TEST_DATA", "false").lower() == "true"

    if not load_test_data:
        logger.info("LOAD_TEST_DATA not set to 'true', skipping demo data loading")
        return 0

    logger.info("=" * 60)
    logger.info("Loading SchemaFusion Demo Data")
    logger.info("=" * 60)

    # Wait for databases to be ready
    logger.info("Waiting for databases to be ready...")
    time.sleep(15)

    results = {
        "PostgreSQL": load_postgres_data(),
        "MySQL": load_mysql_data(),
        "MongoDB": load_mongo_data(),
    }

    logger.info("=" * 60)
    logger.info("Demo Data Loading Summary:")
    for db, success in results.items():
        status = "✓ SUCCESS" if success else "✗ FAILED"
        logger.info(f"  {db}: {status}")
    logger.info("=" * 60)

    if all(results.values()):
        logger.info("All demo data loaded successfully!")
        logger.info("\n📊 Demo Data Ready for Video!")
        logger.info("  - PostgreSQL: customers, products, orders, order_items, reviews")
        logger.info("  - MySQL: users, transactions, user_activity")
        logger.info("  - MongoDB: members, events, product_catalog")
        return 0
    else:
        logger.warning("Some databases failed to load demo data")
        return 1


if __name__ == "__main__":
    sys.exit(main())
