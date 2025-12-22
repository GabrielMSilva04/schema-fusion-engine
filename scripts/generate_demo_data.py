#!/usr/bin/env python3
"""
Demo Data Generator for SchemaFusion Engine
Generates realistic e-commerce data for video demonstrations
"""

import random
from datetime import datetime, timedelta

import requests

# API Configuration
API_BASE = "http://localhost/api"
API_KEY = "dev-key-12345"
HEADERS = {"X-API-Key": API_KEY, "Content-Type": "application/json"}

# Demo data configuration
CUSTOMERS_COUNT = 100
PRODUCTS_COUNT = 50
ORDERS_COUNT = 300
REVIEWS_COUNT = 150

# Sample data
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
    "Hernandez",
    "Lopez",
    "Gonzalez",
    "Wilson",
    "Anderson",
    "Thomas",
    "Taylor",
    "Moore",
    "Jackson",
    "Martin",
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
SEGMENTS = ["Premium", "Standard", "Basic"]

PRODUCT_CATEGORIES = ["Electronics", "Clothing", "Home & Garden", "Sports", "Books", "Toys"]
PRODUCT_ADJECTIVES = ["Premium", "Deluxe", "Pro", "Ultra", "Smart", "Eco", "Compact", "Wireless"]
PRODUCT_NOUNS = [
    "Laptop",
    "Phone",
    "Tablet",
    "Watch",
    "Camera",
    "Speaker",
    "Headphones",
    "Keyboard",
    "Shirt",
    "Pants",
    "Jacket",
    "Shoes",
    "Chair",
    "Desk",
    "Lamp",
    "Ball",
    "Novel",
    "Game",
]

SUPPLIERS = ["TechCorp", "GlobalSupply", "MegaDistributors", "PrimeVendors", "EliteManufacturing"]


def generate_customers():
    """Generate customer data"""
    customers = []
    for i in range(1, CUSTOMERS_COUNT + 1):
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)
        customers.append(
            {
                "id": i,
                "name": f"{first_name} {last_name}",
                "email": f"{first_name.lower()}.{last_name.lower()}@example.com",
                "country": random.choice(COUNTRIES),
                "segment": random.choice(SEGMENTS),
                "join_date": (datetime.now() - timedelta(days=random.randint(1, 730))).strftime(
                    "%Y-%m-%d"
                ),
            }
        )
    return customers


def generate_products():
    """Generate product data"""
    products = []
    for i in range(1, PRODUCTS_COUNT + 1):
        category = random.choice(PRODUCT_CATEGORIES)
        adj = random.choice(PRODUCT_ADJECTIVES)
        noun = random.choice(PRODUCT_NOUNS)
        products.append(
            {
                "id": i,
                "name": f"{adj} {noun}",
                "category": category,
                "price": round(random.uniform(9.99, 999.99), 2),
                "supplier": random.choice(SUPPLIERS),
                "stock": random.randint(0, 500),
            }
        )
    return products


def generate_orders(customers, products):
    """Generate order data"""
    orders = []
    for i in range(1, ORDERS_COUNT + 1):
        customer = random.choice(customers)
        product = random.choice(products)
        quantity = random.randint(1, 5)
        total = round(product["price"] * quantity, 2)
        orders.append(
            {
                "id": i,
                "customer_id": customer["id"],
                "product_id": product["id"],
                "quantity": quantity,
                "total": total,
                "order_date": (datetime.now() - timedelta(days=random.randint(1, 365))).strftime(
                    "%Y-%m-%d"
                ),
                "status": random.choice(["Completed", "Shipped", "Processing", "Cancelled"]),
            }
        )
    return orders


def generate_reviews(customers, products):
    """Generate review data"""
    reviews = []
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

    for i in range(1, REVIEWS_COUNT + 1):
        customer = random.choice(customers)
        product = random.choice(products)
        rating = random.randint(1, 5)
        reviews.append(
            {
                "id": i,
                "product_id": product["id"],
                "customer_id": customer["id"],
                "rating": rating,
                "comment": random.choice(review_comments),
                "review_date": (datetime.now() - timedelta(days=random.randint(1, 365))).strftime(
                    "%Y-%m-%d"
                ),
            }
        )
    return reviews


def create_memory_tables(customers, products, orders, reviews):
    """Create tables in memory catalog using SQL"""
    print("\\n📊 Creating demo tables in memory catalog...")

    # Create customers table
    customers_sql = """
    CREATE TABLE IF NOT EXISTS memory.demo.customers (
        id INTEGER,
        name VARCHAR,
        email VARCHAR,
        country VARCHAR,
        segment VARCHAR,
        join_date DATE
    )
    """

    # Create products table
    products_sql = """
    CREATE TABLE IF NOT EXISTS memory.demo.products (
        id INTEGER,
        name VARCHAR,
        category VARCHAR,
        price DOUBLE,
        supplier VARCHAR,
        stock INTEGER
    )
    """

    # Create orders table
    orders_sql = """
    CREATE TABLE IF NOT EXISTS memory.demo.orders (
        id INTEGER,
        customer_id INTEGER,
        product_id INTEGER,
        quantity INTEGER,
        total DOUBLE,
        order_date DATE,
        status VARCHAR
    )
    """

    # Create reviews table
    reviews_sql = """
    CREATE TABLE IF NOT EXISTS memory.demo.reviews (
        id INTEGER,
        product_id INTEGER,
        customer_id INTEGER,
        rating INTEGER,
        comment VARCHAR,
        review_date DATE
    )
    """

    # Execute table creation queries
    for table_name, sql in [
        ("customers", customers_sql),
        ("products", products_sql),
        ("orders", orders_sql),
        ("reviews", reviews_sql),
    ]:
        try:
            response = requests.post(
                f"{API_BASE}/query/execute",
                headers=HEADERS,
                json={"query": sql, "catalog": "memory", "schema": "demo"},
            )
            if response.status_code == 200:
                print(f"  ✅ Created {table_name} table")
            else:
                print(f"  ⚠️  {table_name} table may already exist or error: {response.text}")
        except Exception as e:
            print(f"  ❌ Error creating {table_name}: {e}")

    # Insert data (Note: Trino memory connector doesn't support INSERT, so we'll note this)
    print("\\n⚠️  Note: Trino memory connector doesn't support INSERT statements.")
    print("   Tables are created but empty. For demo purposes, we'll create fusion views")
    print("   and star schemas using system tables which have real data.")


def create_fusion_views():
    """Create fusion views for demo"""
    print("\\n🔗 Creating fusion views...")

    # Fusion view 1: System queries + tasks
    fusion_view_1 = {
        "view_name": "demo_query_analytics",
        "sources": [
            {"catalog": "system", "schema": "runtime", "table": "queries", "alias": "q"},
            {"catalog": "system", "schema": "runtime", "table": "tasks", "alias": "t"},
        ],
        "matches": [
            {
                "global": "query_id",
                "mappings": [
                    {"source": "q", "column": "query_id"},
                    {"source": "t", "column": "query_id"},
                ],
            },
            {
                "global": "state",
                "mappings": [
                    {"source": "q", "column": "state"},
                    {"source": "t", "column": "state"},
                ],
            },
        ],
        "fusion_type": "union",
        "enable_type_coercion": True,
    }

    try:
        response = requests.post(
            f"{API_BASE}/fusion/create-multi-view", headers=HEADERS, json=fusion_view_1
        )
        if response.status_code == 200:
            print("  ✅ Created fusion view: demo_query_analytics")
        else:
            print(f"  ⚠️  Error creating fusion view: {response.text}")
    except Exception as e:
        print(f"  ❌ Error: {e}")


def create_star_schemas():
    """Create star schemas for demo"""
    print("\\n⭐ Creating star schemas...")

    # Star schema 1: Query Analytics
    star_schema_1 = {
        "star_schema": {
            "name": "demo_query_star",
            "description": "Query analytics star schema for demonstration",
            "fact_table": {
                "name": "query_facts",
                "source_view": "demo_query_analytics",
                "measures": [
                    {
                        "name": "total_queries",
                        "source_column": "query_id",
                        "aggregation": "COUNT",
                        "description": "Total number of queries",
                    }
                ],
                "dimension_keys": ["state"],
                "grain": "One row per query",
            },
            "dimensions": [
                {
                    "name": "query_state_dim",
                    "source_view": "demo_query_analytics",
                    "key_column": "state",
                    "description": "Query state dimension",
                    "attributes": [
                        {
                            "name": "state_name",
                            "source_column": "state",
                            "data_type": "VARCHAR",
                            "description": "Query execution state",
                        }
                    ],
                }
            ],
        }
    }

    try:
        response = requests.post(
            f"{API_BASE}/star-schema/create", headers=HEADERS, json=star_schema_1
        )
        if response.status_code == 200:
            print("  ✅ Created star schema: demo_query_star")
        else:
            print(f"  ⚠️  Error creating star schema: {response.text}")
    except Exception as e:
        print(f"  ❌ Error: {e}")


def main():
    """Main execution"""
    print("=" * 60)
    print("  SchemaFusion Engine - Demo Data Generator")
    print("=" * 60)

    # Generate data
    print("\\n📝 Generating demo data...")
    customers = generate_customers()
    products = generate_products()
    orders = generate_orders(customers, products)
    reviews = generate_reviews(customers, products)

    print(f"  ✅ Generated {len(customers)} customers")
    print(f"  ✅ Generated {len(products)} products")
    print(f"  ✅ Generated {len(orders)} orders")
    print(f"  ✅ Generated {len(reviews)} reviews")

    # Create tables
    create_memory_tables(customers, products, orders, reviews)

    # Create fusion views
    create_fusion_views()

    # Create star schemas
    create_star_schemas()

    print("\\n" + "=" * 60)
    print("  ✅ Demo data generation complete!")
    print("=" * 60)
    print("\\n📹 Ready for video demonstration!")
    print("\\nDemo Features:")
    print("  • Fusion View: demo_query_analytics")
    print("  • Star Schema: demo_query_star")
    print("  • Click-to-query: Click any table in Query Editor sidebar")
    print("\\nSuggested Demo Flow:")
    print("  1. Discovery: Browse system.runtime tables")
    print("  2. Query: Click 'queries' table to auto-populate query")
    print("  3. Fusion: View demo_query_analytics fusion view")
    print("  4. Star Schema: Explore demo_query_star schema")
    print("  5. Analysis: Generate and run OLAP queries")
    print()


if __name__ == "__main__":
    main()
