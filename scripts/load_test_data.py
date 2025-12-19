#!/usr/bin/env python3
"""
Load test data into multiple databases for SchemaFusion testing.

This script populates PostgreSQL, MySQL, and MongoDB with sample datasets
that are useful for testing schema matching, fusion views, and data federation.

Run with: LOAD_TEST_DATA=true python scripts/load_test_data.py
"""

import logging
import os
import sys
import time
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def load_postgres_data():
    """Load test data into PostgreSQL."""
    try:
        import psycopg2

        logger.info("Loading PostgreSQL test data...")

        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            database=os.getenv("POSTGRES_DATABASE", "postgres"),
            user=os.getenv("POSTGRES_USER", "trino"),
            password=os.getenv("POSTGRES_PASSWORD", "trino"),
        )
        cur = conn.cursor()

        # Create customers table
        cur.execute("DROP TABLE IF EXISTS customers CASCADE")
        cur.execute(
            """
            CREATE TABLE customers (
                id SERIAL PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                full_name VARCHAR(255) NOT NULL,
                age INTEGER,
                country VARCHAR(100),
                signup_date DATE,
                is_premium BOOLEAN DEFAULT FALSE
            )
        """
        )

        # Insert sample customers
        customers = [
            ("john.doe@email.com", "John Doe", 32, "USA", "2023-01-15", True),
            ("jane.smith@email.com", "Jane Smith", 28, "UK", "2023-02-20", False),
            ("bob.johnson@email.com", "Bob Johnson", 45, "Canada", "2023-03-10", True),
            ("alice.williams@email.com", "Alice Williams", 35, "Australia", "2023-04-05", False),
            ("charlie.brown@email.com", "Charlie Brown", 29, "USA", "2023-05-12", True),
        ]

        cur.executemany(
            "INSERT INTO customers (email, full_name, age, country, signup_date, is_premium) VALUES (%s, %s, %s, %s, %s, %s)",
            customers,
        )

        # Create orders table
        cur.execute("DROP TABLE IF EXISTS orders CASCADE")
        cur.execute(
            """
            CREATE TABLE orders (
                order_id SERIAL PRIMARY KEY,
                customer_id INTEGER REFERENCES customers(id),
                order_date TIMESTAMP NOT NULL,
                total_amount DECIMAL(10, 2),
                status VARCHAR(50)
            )
        """
        )

        # Insert sample orders
        orders = [
            (1, "2023-06-01 10:30:00", 125.50, "completed"),
            (1, "2023-07-15 14:20:00", 89.99, "completed"),
            (2, "2023-06-10 09:15:00", 234.00, "completed"),
            (3, "2023-07-01 16:45:00", 456.78, "pending"),
            (4, "2023-07-20 11:30:00", 78.50, "completed"),
            (5, "2023-08-05 13:00:00", 199.99, "shipped"),
        ]

        cur.executemany(
            "INSERT INTO orders (customer_id, order_date, total_amount, status) VALUES (%s, %s, %s, %s)",
            orders,
        )

        # Create products table
        cur.execute("DROP TABLE IF EXISTS products CASCADE")
        cur.execute(
            """
            CREATE TABLE products (
                product_id SERIAL PRIMARY KEY,
                product_name VARCHAR(255) NOT NULL,
                category VARCHAR(100),
                price DECIMAL(10, 2),
                stock_quantity INTEGER
            )
        """
        )

        products = [
            ("Laptop Pro 15", "Electronics", 1299.99, 50),
            ("Wireless Mouse", "Electronics", 29.99, 200),
            ("Office Chair", "Furniture", 249.99, 75),
            ("Coffee Maker", "Appliances", 89.99, 120),
            ("Desk Lamp", "Furniture", 45.50, 150),
        ]

        cur.executemany(
            "INSERT INTO products (product_name, category, price, stock_quantity) VALUES (%s, %s, %s, %s)",
            products,
        )

        conn.commit()
        cur.close()
        conn.close()

        logger.info("✓ PostgreSQL test data loaded successfully")
        return True

    except Exception as e:
        logger.error(f"Failed to load PostgreSQL data: {e}")
        return False


def load_mysql_data():
    """Load test data into MySQL."""
    try:
        import pymysql  # type: ignore[import-untyped]

        logger.info("Loading MySQL test data...")

        conn = pymysql.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            port=int(os.getenv("MYSQL_PORT", "3307")),
            database=os.getenv("MYSQL_DATABASE", "mysql"),
            user=os.getenv("MYSQL_USER", "trino"),
            password=os.getenv("MYSQL_PASSWORD", "trino"),
        )
        cur = conn.cursor()

        # Create users table (similar to customers but different names)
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
                account_type VARCHAR(50)
            )
        """
        )

        # Insert sample users (some overlap with PostgreSQL customers)
        users = [
            (
                "john.doe@email.com",
                "John Doe",
                1991,
                "United States",
                "2023-01-15 08:00:00",
                "premium",
            ),
            (
                "jane.smith@email.com",
                "Jane Smith",
                1995,
                "United Kingdom",
                "2023-02-20 10:30:00",
                "free",
            ),
            (
                "sam.wilson@email.com",
                "Sam Wilson",
                1988,
                "Germany",
                "2023-06-01 14:20:00",
                "premium",
            ),
            (
                "emma.davis@email.com",
                "Emma Davis",
                1992,
                "France",
                "2023-07-10 09:15:00",
                "free",
            ),
        ]

        cur.executemany(
            "INSERT INTO users (email_address, name, birth_year, location, created_at, account_type) VALUES (%s, %s, %s, %s, %s, %s)",
            users,
        )

        # Create transactions table
        cur.execute("DROP TABLE IF EXISTS transactions")
        cur.execute(
            """
            CREATE TABLE transactions (
                transaction_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                transaction_date DATETIME NOT NULL,
                amount DECIMAL(10, 2),
                payment_method VARCHAR(50),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """
        )

        transactions = [
            (1, "2023-06-05 11:20:00", 99.99, "credit_card"),
            (1, "2023-07-20 15:45:00", 149.50, "paypal"),
            (2, "2023-06-15 09:30:00", 299.00, "credit_card"),
            (3, "2023-07-25 14:10:00", 79.99, "debit_card"),
        ]

        cur.executemany(
            "INSERT INTO transactions (user_id, transaction_date, amount, payment_method) VALUES (%s, %s, %s, %s)",
            transactions,
        )

        conn.commit()
        cur.close()
        conn.close()

        logger.info("✓ MySQL test data loaded successfully")
        return True

    except Exception as e:
        logger.error(f"Failed to load MySQL data: {e}")
        return False


def load_mongo_data():
    """Load test data into MongoDB."""
    try:
        from pymongo import MongoClient

        logger.info("Loading MongoDB test data...")

        client = MongoClient(
            host=os.getenv("MONGO_HOST", "localhost"),
            port=int(os.getenv("MONGO_PORT", "27017")),
            username=os.getenv("MONGO_USER", "trino"),
            password=os.getenv("MONGO_PASSWORD", "trino"),
        )
        db = client[os.getenv("MONGO_DATABASE", "testdb")]

        # Create members collection (similar structure but document-based)
        members = db.members
        members.drop()

        member_docs = [
            {
                "_id": "user_001",
                "email": "john.doe@email.com",
                "profile": {"fullName": "John Doe", "age": 32, "country": "USA"},
                "preferences": {"newsletter": True, "notifications": True},
                "joinDate": datetime(2023, 1, 15),
            },
            {
                "_id": "user_002",
                "email": "mike.taylor@email.com",
                "profile": {"fullName": "Mike Taylor", "age": 38, "country": "Canada"},
                "preferences": {"newsletter": False, "notifications": True},
                "joinDate": datetime(2023, 3, 20),
            },
            {
                "_id": "user_003",
                "email": "sarah.johnson@email.com",
                "profile": {"fullName": "Sarah Johnson", "age": 27, "country": "Australia"},
                "preferences": {"newsletter": True, "notifications": False},
                "joinDate": datetime(2023, 5, 10),
            },
        ]

        members.insert_many(member_docs)

        # Create events collection
        events = db.events
        events.drop()

        event_docs = [
            {
                "userId": "user_001",
                "eventType": "login",
                "timestamp": datetime.now() - timedelta(days=1),
                "metadata": {"ip": "192.168.1.1", "device": "desktop"},
            },
            {
                "userId": "user_001",
                "eventType": "purchase",
                "timestamp": datetime.now() - timedelta(hours=12),
                "metadata": {"amount": 125.50, "productId": "prod_123"},
            },
            {
                "userId": "user_002",
                "eventType": "login",
                "timestamp": datetime.now() - timedelta(hours=5),
                "metadata": {"ip": "10.0.0.5", "device": "mobile"},
            },
        ]

        events.insert_many(event_docs)

        client.close()

        logger.info("✓ MongoDB test data loaded successfully")
        return True

    except Exception as e:
        logger.error(f"Failed to load MongoDB data: {e}")
        return False


def main():
    """Main function to load all test data."""
    load_test_data = os.getenv("LOAD_TEST_DATA", "false").lower() == "true"

    if not load_test_data:
        logger.info("LOAD_TEST_DATA not set to 'true', skipping test data loading")
        return 0

    logger.info("=" * 60)
    logger.info("Loading SchemaFusion Test Data")
    logger.info("=" * 60)

    # Wait for databases to be ready
    logger.info("Waiting for databases to be ready...")
    time.sleep(10)

    results = {
        "PostgreSQL": load_postgres_data(),
        "MySQL": load_mysql_data(),
        "MongoDB": load_mongo_data(),
    }

    logger.info("=" * 60)
    logger.info("Test Data Loading Summary:")
    for db, success in results.items():
        status = "✓ SUCCESS" if success else "✗ FAILED"
        logger.info(f"  {db}: {status}")
    logger.info("=" * 60)

    if all(results.values()):
        logger.info("All test data loaded successfully!")
        return 0
    else:
        logger.warning("Some databases failed to load test data")
        return 1


if __name__ == "__main__":
    sys.exit(main())
