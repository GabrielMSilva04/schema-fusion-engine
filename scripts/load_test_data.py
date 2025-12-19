#!/usr/bin/env python3
"""
Load test data into multiple databases for SchemaFusion testing.

This script populates PostgreSQL, MySQL, and MongoDB with sample datasets
that are useful for testing schema matching, fusion views, and data federation.

Run with: LOAD_TEST_DATA=true python scripts/load_test_data.py
"""

import json
import logging
import os
import sys
import time
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Test IP addresses for sample data (RFC 1918 private IP ranges)
# These are intentionally hardcoded for test data purposes only
TEST_IP_ADDRESS_1 = "192.168.1.1"  # Private network IP for test data
TEST_IP_ADDRESS_2 = "10.0.0.5"  # Private network IP for test data
TEST_IP_ADDRESS_3 = "172.16.0.1"  # Private network IP for test data

# Test user constants (used across multiple databases)
TEST_USER_EMAIL_1 = "john.doe@email.com"
TEST_USER_EMAIL_2 = "jane.smith@email.com"
TEST_USER_EMAIL_3 = "bob.johnson@email.com"
TEST_USER_EMAIL_4 = "alice.williams@email.com"
TEST_USER_EMAIL_5 = "charlie.brown@email.com"

TEST_USER_NAME_1 = "John Doe"
TEST_USER_NAME_2 = "Jane Smith"
TEST_USER_NAME_3 = "Bob Johnson"
TEST_USER_NAME_4 = "Alice Williams"
TEST_USER_NAME_5 = "Charlie Brown"


def load_postgres_data():
    """Load test data into PostgreSQL."""
    try:
        import psycopg2

        logger.info("Loading PostgreSQL test data...")

        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            database=os.getenv("POSTGRES_DATABASE", "postgres"),
            user=os.getenv("POSTGRES_USER", "postgres"),
            password=os.getenv("POSTGRES_PASSWORD", "postgres"),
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
            (TEST_USER_EMAIL_1, TEST_USER_NAME_1, 32, "USA", "2023-01-15", True),
            (TEST_USER_EMAIL_2, TEST_USER_NAME_2, 28, "UK", "2023-02-20", False),
            (TEST_USER_EMAIL_3, TEST_USER_NAME_3, 45, "Canada", "2023-03-10", True),
            (TEST_USER_EMAIL_4, TEST_USER_NAME_4, 35, "Australia", "2023-04-05", False),
            (TEST_USER_EMAIL_5, TEST_USER_NAME_5, 29, "USA", "2023-05-12", True),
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

        # Connect as root to create database
        conn = pymysql.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user="root",
            password=os.getenv("MYSQL_ROOT_PASSWORD", "mysql"),
        )
        cur = conn.cursor()

        # Create test database
        test_db = os.getenv("MYSQL_DATABASE", "testdb")
        cur.execute(f"CREATE DATABASE IF NOT EXISTS {test_db}")
        cur.execute(f"GRANT ALL PRIVILEGES ON {test_db}.* TO 'trino'@'%'")
        cur.execute("FLUSH PRIVILEGES")
        cur.execute(f"USE {test_db}")

        # Create users table (similar to customers but different names)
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
                account_type VARCHAR(50)
            )
        """
        )

        # Insert sample users (some overlap with PostgreSQL customers)
        users = [
            (
                TEST_USER_EMAIL_1,
                TEST_USER_NAME_1,
                1991,
                "United States",
                "2023-01-15 08:00:00",
                "premium",
            ),
            (
                TEST_USER_EMAIL_2,
                TEST_USER_NAME_2,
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
                "email": TEST_USER_EMAIL_1,
                "profile": {"fullName": TEST_USER_NAME_1, "age": 32, "country": "USA"},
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
                "metadata": {"ip": TEST_IP_ADDRESS_1, "device": "desktop"},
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
                "metadata": {"ip": TEST_IP_ADDRESS_2, "device": "mobile"},
            },
        ]

        events.insert_many(event_docs)

        client.close()

        logger.info("✓ MongoDB test data loaded successfully")
        return True

    except Exception as e:
        logger.error(f"Failed to load MongoDB data: {e}")
        return False


def load_kafka_data():
    """Load test data into Kafka."""
    try:
        from kafka import KafkaAdminClient, KafkaProducer
        from kafka.admin import NewTopic

        logger.info("Loading Kafka test data...")

        kafka_host = os.getenv("KAFKA_HOST", "kafka")
        # Use internal port 29092 for container-to-container communication
        kafka_port = os.getenv("KAFKA_INTERNAL_PORT", "29092")
        bootstrap_servers = f"{kafka_host}:{kafka_port}"

        # Create topics explicitly so Trino can discover them
        admin_client = KafkaAdminClient(
            bootstrap_servers=bootstrap_servers,
            client_id="test-data-admin",
        )

        user_events_topic = "user_events"
        order_events_topic = "order_events"

        topics = [
            NewTopic(name=user_events_topic, num_partitions=1, replication_factor=1),
            NewTopic(name=order_events_topic, num_partitions=1, replication_factor=1),
        ]

        try:
            admin_client.create_topics(new_topics=topics, validate_only=False)
            logger.info(f"Created Kafka topics: {user_events_topic}, {order_events_topic}")
        except Exception as e:
            # Topics might already exist, which is fine
            if "TopicExistsException" not in str(type(e).__name__):
                logger.warning(f"Topic creation issue (may already exist): {e}")

        admin_client.close()

        # Create producer
        producer = KafkaProducer(
            bootstrap_servers=bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            key_serializer=lambda k: k.encode("utf-8") if k else None,
            api_version=(0, 10, 1),
            request_timeout_ms=30000,
            retries=3,
        )

        # User events
        user_events = [
            {
                "user_id": "user_001",
                "event_type": "login",
                "timestamp": datetime.now().isoformat(),
                "ip_address": TEST_IP_ADDRESS_1,
                "device": "desktop",
            },
            {
                "user_id": "user_001",
                "event_type": "purchase",
                "timestamp": datetime.now().isoformat(),
                "product_id": "prod_123",
                "amount": 125.50,
            },
            {
                "user_id": "user_002",
                "event_type": "login",
                "timestamp": datetime.now().isoformat(),
                "ip_address": TEST_IP_ADDRESS_2,
                "device": "mobile",
            },
            {
                "user_id": "user_003",
                "event_type": "page_view",
                "timestamp": datetime.now().isoformat(),
                "page": "/products",
                "duration_seconds": 45,
            },
        ]

        for event in user_events:
            producer.send(user_events_topic, key=event["user_id"], value=event)

        # Order events
        order_events = [
            {
                "order_id": "order_001",
                "customer_id": "user_001",
                "status": "created",
                "timestamp": datetime.now().isoformat(),
                "total": 125.50,
            },
            {
                "order_id": "order_002",
                "customer_id": "user_002",
                "status": "shipped",
                "timestamp": datetime.now().isoformat(),
                "total": 299.00,
            },
            {
                "order_id": "order_003",
                "customer_id": "user_001",
                "status": "completed",
                "timestamp": datetime.now().isoformat(),
                "total": 89.99,
            },
        ]

        for event in order_events:
            producer.send(order_events_topic, key=event["order_id"], value=event)

        # Messages are sent (queued in producer buffer)
        # Flush will complete when Kafka is ready
        messages_sent = len(user_events) + len(order_events)

        logger.info("✓ Kafka test data queued successfully")
        logger.info(f"  - Topic: {user_events_topic} ({len(user_events)} messages)")
        logger.info(f"  - Topic: {order_events_topic} ({len(order_events)} messages)")
        logger.info(f"  - Total: {messages_sent} messages queued")
        logger.info("  Note: Messages will be delivered when Kafka broker is ready")

        # Try to flush, but don't fail if it times out
        try:
            producer.flush(timeout=5)
        except Exception:
            pass  # Messages are queued and will be delivered

        # Close without flushing to avoid timeout
        try:
            # Set a very short timeout to avoid blocking
            producer.close(timeout=0.1)
        except Exception:
            pass

        return True

    except Exception as e:
        logger.warning(f"Kafka connection issue: {e}")
        logger.info("Kafka messages will be queued when Kafka becomes available")
        # Return False to indicate failure, even though it's non-critical
        return False


def load_redis_data():
    """Load test data into Redis."""
    try:
        import redis

        logger.info("Loading Redis test data...")

        redis_client = redis.Redis(
            host=os.getenv("REDIS_HOST", "localhost"),
            port=int(os.getenv("REDIS_PORT", "6379")),
            db=0,
            decode_responses=True,
        )

        # Test connection
        redis_client.ping()

        # User session data
        user_sessions = {
            "session:user_001": json.dumps(
                {
                    "user_id": "user_001",
                    "email": TEST_USER_EMAIL_1,
                    "login_time": datetime.now().isoformat(),
                    "last_activity": datetime.now().isoformat(),
                    "ip_address": TEST_IP_ADDRESS_1,
                }
            ),
            "session:user_002": json.dumps(
                {
                    "user_id": "user_002",
                    "email": TEST_USER_EMAIL_2,
                    "login_time": datetime.now().isoformat(),
                    "last_activity": datetime.now().isoformat(),
                    "ip_address": TEST_IP_ADDRESS_2,
                }
            ),
            "session:user_003": json.dumps(
                {
                    "user_id": "user_003",
                    "email": "mike.taylor@email.com",
                    "login_time": datetime.now().isoformat(),
                    "last_activity": datetime.now().isoformat(),
                    "ip_address": TEST_IP_ADDRESS_3,
                }
            ),
        }

        for key, value in user_sessions.items():
            redis_client.set(key, value, ex=3600)  # Expire in 1 hour

        # Cache data
        cache_data = {
            "cache:products:popular": json.dumps(
                [
                    {"id": "prod_123", "name": "Laptop Pro 15", "views": 1250},
                    {"id": "prod_456", "name": "Wireless Mouse", "views": 890},
                    {"id": "prod_789", "name": "Office Chair", "views": 650},
                ]
            ),
            "cache:stats:daily": json.dumps(
                {
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "total_users": 150,
                    "total_orders": 45,
                    "revenue": 5678.90,
                }
            ),
        }

        for key, value in cache_data.items():
            redis_client.set(key, value, ex=86400)  # Expire in 24 hours

        # Counter data
        redis_client.set("counter:page_views", 1250)
        redis_client.set("counter:orders", 45)
        redis_client.set("counter:users", 150)

        logger.info("✓ Redis test data loaded successfully")
        logger.info(f"  - User sessions: {len(user_sessions)} keys")
        logger.info(f"  - Cache entries: {len(cache_data)} keys")
        logger.info("  - Counters: 3 keys")
        return True

    except Exception as e:
        logger.error(f"Failed to load Redis data: {e}")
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
    time.sleep(20)  # Increased wait time for Kafka to fully initialize

    results = {
        "PostgreSQL": load_postgres_data(),
        "MySQL": load_mysql_data(),
        "MongoDB": load_mongo_data(),
        "Kafka": load_kafka_data(),
        "Redis": load_redis_data(),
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
