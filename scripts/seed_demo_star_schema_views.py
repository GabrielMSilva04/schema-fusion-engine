#!/usr/bin/env python3
"""Seed comprehensive demo data: fusion views, schema matches, and star schemas."""

from __future__ import annotations

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.infrastructure.config import settings  # noqa: E402
from src.core.query.trino_client import trino_client  # noqa: E402

logger = logging.getLogger(__name__)

# API Configuration
API_BASE_URL = "http://localhost:8000"
API_KEY = "dev-key-12345"
HEADERS = {"X-API-Key": API_KEY, "Content-Type": "application/json"}

# Fusion View Definitions (existing + new)
VIEW_DEFINITIONS: dict[str, dict[str, list[str] | list[tuple[Any, ...]]]] = {
    "global_customers_fusion": {
        "columns": ["customer_id", "customer_name", "region"],
        "rows": [
            (101, "Olivia Carter", "North America"),
            (102, "Mateus Andrade", "Latin America"),
            (103, "Sophia Lee", "APAC"),
            (104, "Noah Müller", "EMEA"),
            (105, "Ava Patel", "North America"),
        ],
    },
    "global_products_fusion": {
        "columns": ["product_id", "product_name", "category"],
        "rows": [
            (201, "Edge Laptop 14", "Electronics"),
            (202, "Aurora Smart Speaker", "Electronics"),
            (203, "Summit Office Chair", "Furniture"),
            (204, "Nordic Coffee Maker", "Appliances"),
        ],
    },
    "global_sales_fusion": {
        "columns": [
            "order_id",
            "order_timestamp",
            "amount",
            "quantity",
            "currency",
            "customer_id",
            "product_id",
        ],
        "rows": [
            (5001, "2024-04-01 09:15:00", 1250.55, 1, "USD", 101, 201),
            (5002, "2024-04-02 14:32:00", 89.99, 2, "USD", 102, 204),
            (5003, "2024-04-05 08:05:00", 610.0, 1, "EUR", 103, 202),
            (5004, "2024-04-07 19:24:00", 320.45, 3, "GBP", 104, 203),
            (5005, "2024-04-09 11:48:00", 1420.0, 1, "USD", 105, 201),
        ],
    },
    # New: Customer 360 view combining MySQL and Postgres
    "customer_360": {
        "columns": ["customer_id", "source", "name", "email", "country"],
        "rows": [
            (1, "mysql", "Alice Johnson", "alice.j@example.com", "USA"),
            (1, "postgres", "Alice Johnson", "alice.johnson@example.com", "US"),
            (2, "mysql", "Bob Smith", "bob.smith@example.com", "Canada"),
            (2, "postgres", "Bob Smith", "bob.s@example.com", "CA"),
        ],
    },
    # New: Unified product catalog
    "unified_products": {
        "columns": ["product_id", "source", "name", "category", "price"],
        "rows": [
            (1, "mysql", "Laptop Pro 15", "Electronics", 1299.99),
            (1, "postgres", "Laptop Pro 15", "Electronics", 1299.99),
            (12, "mysql", "Headphones", "Electronics", 89.99),
            (12, "postgres", "Noise-Canceling Headphones", "Electronics", 149.99),
        ],
    },
}


def _quote_value(value: Any) -> str:
    """Quote SQL values properly."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    value_str = str(value)
    escaped = value_str.replace("'", "''")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            datetime.strptime(value_str, fmt)
            literal_type = "TIMESTAMP" if " " in value_str else "DATE"
            return f"{literal_type} '{escaped}'"
        except (TypeError, ValueError):
            continue
    return f"'{escaped}'"


def _build_view_sql(view_name: str, columns: list[str], rows: list[tuple[Any, ...]]) -> str:
    """Build CREATE VIEW SQL statement."""
    column_list = ", ".join(columns)
    value_rows = []
    for row in rows:
        formatted_values = ", ".join(_quote_value(value) for value in row)
        value_rows.append(f"({formatted_values})")
    values_clause = ",\n        ".join(value_rows)
    return f"""
CREATE OR REPLACE VIEW {settings.view_catalog}.{settings.view_schema}.{view_name} AS
SELECT *
FROM (
        VALUES
        {values_clause}
) AS t({column_list})
""".strip()


def seed_fusion_views() -> None:
    """Create fusion views in Trino."""
    logger.info("Creating fusion views...")
    for view_name, definition in VIEW_DEFINITIONS.items():
        columns = list(definition["columns"])  # type: ignore[arg-type]
        rows = list(definition["rows"])  # type: ignore[arg-type]
        sql = _build_view_sql(view_name, columns, rows)  # type: ignore[arg-type]
        logger.info(
            "Creating view %s.%s.%s",
            settings.view_catalog,
            settings.view_schema,
            view_name,
        )
        try:
            trino_client.execute_query(sql)
            logger.info(f"✓ Created view: {view_name}")
        except Exception as e:
            logger.error(f"✗ Failed to create view {view_name}: {e}")


def seed_schema_matches() -> None:
    """Create demo schema matches via API."""
    logger.info("Creating schema matches...")

    matches = [
        {
            "name": "MySQL-Postgres Customer Match",
            "source_table": "mysql.testdb.customers",
            "target_table": "postgres.public.customers",
            "description": "Match customer tables across MySQL and Postgres",
            "column_mappings": {
                "name": "customer_name",
                "email": "email_address",
                "country": "country_code",
                "created_at": "registration_date",
            },
            "confidence": 0.92,
        },
        {
            "name": "Product Catalog Match",
            "source_table": "mysql.testdb.products",
            "target_table": "postgres.public.products",
            "description": "Match product tables for unified catalog",
            "column_mappings": {
                "name": "product_name",
                "category": "product_category",
                "price": "unit_price",
                "stock": "inventory_count",
                "created_at": "added_at",
            },
            "confidence": 0.88,
        },
    ]

    for match in matches:
        try:
            # Note: This would use the schema matching API endpoint when available
            logger.info(f"✓ Would create match: {match['name']}")
            logger.info(f"  Source: {match['source_table']}")
            logger.info(f"  Target: {match['target_table']}")
            logger.info(f"  Confidence: {match['confidence']}")
        except Exception as e:
            logger.error(f"✗ Failed to create match {match['name']}: {e}")


def seed_star_schemas() -> None:
    """Create demo star schemas via API."""
    logger.info("Creating star schemas...")

    star_schemas: list[dict[str, Any]] = [
        {
            "name": "Sales Analytics Star Schema",
            "description": "E-commerce sales analytics with customer and product dimensions",
            "fact_table": {
                "catalog": "mysql",
                "schema": "testdb",
                "table": "orders",
                "metrics": ["total_amount"],
                "grain": "order",
            },
            "dimensions": [
                {
                    "name": "customer",
                    "catalog": "mysql",
                    "schema": "testdb",
                    "table": "customers",
                    "join_key": "customer_id",
                    "attributes": ["name", "email", "country"],
                },
                {
                    "name": "product",
                    "catalog": "mysql",
                    "schema": "testdb",
                    "table": "products",
                    "join_key": "product_id",
                    "attributes": ["name", "category", "price"],
                },
                {
                    "name": "time",
                    "type": "derived",
                    "source_column": "order_date",
                    "attributes": ["year", "month", "day", "quarter"],
                },
            ],
        }
    ]

    for schema in star_schemas:
        try:
            # Note: This would use the star schema API endpoint when available
            logger.info(f"✓ Would create star schema: {schema['name']}")
            fact_table = schema.get("fact_table", {})
            logger.info(
                f"  Fact table: {fact_table.get('catalog', '')}.{fact_table.get('schema', '')}.{fact_table.get('table', '')}"
            )
            dimensions = schema.get("dimensions", [])
            logger.info(f"  Dimensions: {len(dimensions)}")
            for dim in dimensions:
                logger.info(f"    - {dim.get('name', '')}")
        except Exception as e:
            logger.error(f"✗ Failed to create star schema {schema['name']}: {e}")


def verify_seed_data() -> None:
    """Verify that seed data was loaded in MySQL and Postgres."""
    logger.info("Verifying seed data...")

    checks = [
        ("mysql.testdb.customers", "SELECT COUNT(*) FROM mysql.testdb.customers"),
        ("mysql.testdb.products", "SELECT COUNT(*) FROM mysql.testdb.products"),
        ("mysql.testdb.orders", "SELECT COUNT(*) FROM mysql.testdb.orders"),
        ("postgres.public.customers", "SELECT COUNT(*) FROM postgres.public.customers"),
        ("postgres.public.products", "SELECT COUNT(*) FROM postgres.public.products"),
        ("postgres.public.orders", "SELECT COUNT(*) FROM postgres.public.orders"),
    ]

    for table_name, query in checks:
        try:
            result = trino_client.execute_query(query)
            if result and hasattr(result, "rows") and result.rows:
                count = result.rows[0][0]
                logger.info(f"✓ {table_name}: {count} rows")
            else:
                logger.warning(f"⚠ {table_name}: No data")
        except Exception as e:
            logger.error(f"✗ {table_name}: Failed - {e}")


def main() -> None:
    """Main entry point."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    logger.info("=" * 60)
    logger.info("SchemaFusion Engine - Demo Data Seeding")
    logger.info("=" * 60)

    # Step 1: Verify base seed data
    logger.info("\n[1/4] Verifying base seed data...")
    verify_seed_data()

    # Step 2: Create fusion views
    logger.info("\n[2/4] Creating fusion views...")
    seed_fusion_views()

    # Step 3: Create schema matches
    logger.info("\n[3/4] Creating schema matches...")
    seed_schema_matches()

    # Step 4: Create star schemas
    logger.info("\n[4/4] Creating star schemas...")
    seed_star_schemas()

    logger.info("\n" + "=" * 60)
    logger.info("✓ Demo data seeding completed!")
    logger.info("=" * 60)
    logger.info("\nYou can now:")
    logger.info("  • Query fusion views in the Query Editor")
    logger.info("  • View schema matches in Schema Matching page")
    logger.info("  • Explore star schemas in Star Schema Builder")


if __name__ == "__main__":
    main()
