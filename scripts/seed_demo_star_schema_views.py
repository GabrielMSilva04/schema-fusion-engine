#!/usr/bin/env python3
"""Seed deterministic demo fusion views for the Star Schema UI."""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Any, Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.infrastructure.config import settings
from src.core.query.trino_client import trino_client

logger = logging.getLogger(__name__)

VIEW_DEFINITIONS: dict[str, dict[str, Iterable[Iterable[Any]]]] = {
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
}


def _quote_value(value: Any) -> str:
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


def _build_view_sql(view_name: str, columns: Iterable[str], rows: Iterable[Iterable[Any]]) -> str:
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


def seed_views() -> None:
    for view_name, definition in VIEW_DEFINITIONS.items():
        sql = _build_view_sql(view_name, definition["columns"], definition["rows"])
        logger.info(
            "Creating view %s.%s.%s",
            settings.view_catalog,
            settings.view_schema,
            view_name,
        )
        trino_client.execute_query(sql)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logger.info(
        "Seeding demo views into %s.%s",
        settings.view_catalog,
        settings.view_schema,
    )
    seed_views()
    logger.info("Seeded demo fusion views successfully.")


if __name__ == "__main__":
    main()
