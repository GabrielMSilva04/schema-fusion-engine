"""Schema Matching Engine - Automatic column matching across data sources."""

import logging
from typing import Any

from Levenshtein import ratio

from src.core.trino_client import trino_client

logger = logging.getLogger(__name__)


def fetch_columns(catalog: str, schema: str, table: str) -> list[str]:
    """
    Fetch column names from a table using Trino.

    Args:
        catalog: Catalog name (e.g., 'postgres', 'mongo')
        schema: Schema name (e.g., 'public', 'testdb')
        table: Table name

    Returns:
        List of column names
    """
    try:
        table_info = trino_client.get_table_info(catalog, schema, table)
        return [col["name"] for col in table_info["columns"]]
    except Exception as exc:
        logger.error(
            f"Failed to fetch columns for {catalog}.{schema}.{table}: {exc}",
        )
        raise


def find_matches(
    source_a_cols: list[str],
    source_b_cols: list[str],
    threshold: float = 0.8,
) -> list[dict[str, Any]]:
    """
    Compare two lists of columns and return likely matches using Levenshtein distance.

    Args:
        source_a_cols: List of column names from source A
        source_b_cols: List of column names from source B
        threshold: Minimum confidence score (0.0 to 1.0) to consider a match

    Returns:
        List of match dictionaries with source_col, target_col, and confidence
    """
    matches = []
    used_target_cols = set()

    for col_a in source_a_cols:
        best_match = None
        best_score = 0.0

        for col_b in source_b_cols:
            if col_b in used_target_cols:
                continue  # Avoid duplicate matches

            score = ratio(col_a.lower(), col_b.lower())
            if score > best_score:
                best_score = score
                best_match = col_b

        if best_match and best_score >= threshold:
            matches.append(
                {
                    "source_col": col_a,
                    "target_col": best_match,
                    "confidence": round(best_score, 3),
                },
            )
            used_target_cols.add(best_match)

    return matches


def match_tables(
    catalog_a: str,
    schema_a: str,
    table_a: str,
    catalog_b: str,
    schema_b: str,
    table_b: str,
    threshold: float = 0.8,
) -> dict[str, Any]:
    """
    Match columns between two tables across different catalogs.

    Args:
        catalog_a: Source catalog name
        schema_a: Source schema name
        table_a: Source table name
        catalog_b: Target catalog name
        schema_b: Target schema name
        table_b: Target table name
        threshold: Minimum confidence threshold for matches

    Returns:
        Dictionary with match results including matches and metadata
    """
    try:
        cols_a = fetch_columns(catalog_a, schema_a, table_a)
        cols_b = fetch_columns(catalog_b, schema_b, table_b)

        matches = find_matches(cols_a, cols_b, threshold)

        return {
            "source": {
                "catalog": catalog_a,
                "schema": schema_a,
                "table": table_a,
                "columns": cols_a,
            },
            "target": {
                "catalog": catalog_b,
                "schema": schema_b,
                "table": table_b,
                "columns": cols_b,
            },
            "matches": matches,
            "match_count": len(matches),
            "threshold": threshold,
        }
    except Exception as exc:
        logger.error(f"Failed to match tables: {exc}")
        raise


# TODO: Add function to match all tables across catalogs
# TODO: Add function to find best join keys (ID columns, foreign keys)
# TODO: Add support for type-aware matching (consider column types)
# TODO: Add caching of match results to avoid re-computation

