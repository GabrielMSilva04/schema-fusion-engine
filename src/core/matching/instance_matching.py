"""Instance-based matching - Match columns based on data content analysis.

This module implements instance-based matching that analyzes actual data values
to find column matches, complementing schema-based matching (name similarity).
"""

import logging
from collections import Counter
from typing import Any

from src.core.query.trino_client import trino_client

logger = logging.getLogger(__name__)

# Default sample size for instance-based matching
DEFAULT_SAMPLE_SIZE = 1000


def sample_column_values(
    catalog: str,
    schema: str,
    table: str,
    column: str,
    sample_size: int = DEFAULT_SAMPLE_SIZE,
) -> list[Any]:
    """
    Sample values from a column for instance-based matching.

    Args:
        catalog: Catalog name
        schema: Schema name
        table: Table name
        column: Column name
        sample_size: Number of values to sample

    Returns:
        List of sampled values
    """
    try:
        # Use DISTINCT to get unique values, then sample
        query = f"""
        SELECT DISTINCT CAST({column} AS VARCHAR) as value
        FROM {catalog}.{schema}.{table}
        WHERE {column} IS NOT NULL
        LIMIT {sample_size}
        """
        rows = trino_client.execute_query(query, catalog=catalog, schema=schema)
        # Extract values from result rows (rows are tuples)
        values = []
        for row in rows:
            if row and len(row) > 0:
                values.append(row[0])
        return values
    except Exception as exc:
        logger.warning(
            f"Failed to sample values from {catalog}.{schema}.{table}.{column}: {exc}",
        )
        return []


def calculate_value_overlap(
    values_a: list[Any],
    values_b: list[Any],
) -> float:
    """
    Calculate the overlap ratio between two sets of values.

    Args:
        values_a: Values from column A
        values_b: Values from column B

    Returns:
        Overlap ratio (0.0 to 1.0)
    """
    if not values_a or not values_b:
        return 0.0

    set_a = set(str(v).lower().strip() for v in values_a if v is not None)
    set_b = set(str(v).lower().strip() for v in values_b if v is not None)

    if not set_a or not set_b:
        return 0.0

    intersection = len(set_a & set_b)
    union = len(set_a | set_b)

    if union == 0:
        return 0.0

    # Jaccard similarity (intersection over union)
    return intersection / union


def calculate_distribution_similarity(
    values_a: list[Any],
    values_b: list[Any],
) -> float:
    """
    Calculate distribution similarity between two columns.

    Uses frequency distribution comparison.

    Args:
        values_a: Values from column A
        values_b: Values from column B

    Returns:
        Distribution similarity score (0.0 to 1.0)
    """
    if not values_a or not values_b:
        return 0.0

    # Normalize values for comparison
    normalized_a = [str(v).lower().strip() for v in values_a if v is not None]
    normalized_b = [str(v).lower().strip() for v in values_b if v is not None]

    if not normalized_a or not normalized_b:
        return 0.0

    # Calculate frequency distributions
    freq_a = Counter(normalized_a)
    freq_b = Counter(normalized_b)

    # Get all unique values
    all_values = set(normalized_a) | set(normalized_b)

    if not all_values:
        return 0.0

    # Calculate cosine similarity of frequency vectors
    dot_product = sum(freq_a.get(v, 0) * freq_b.get(v, 0) for v in all_values)
    norm_a = sum(freq_a[v] ** 2 for v in normalized_a) ** 0.5
    norm_b = sum(freq_b[v] ** 2 for v in normalized_b) ** 0.5

    if norm_a == 0 or norm_b == 0:
        return 0.0

    result: float = float(dot_product / (norm_a * norm_b))
    return result


def calculate_value_range_similarity(
    values_a: list[Any],
    values_b: list[Any],
) -> float:
    """
    Calculate similarity based on value ranges (for numeric columns).

    Args:
        values_a: Values from column A
        values_b: Values from column B

    Returns:
        Range similarity score (0.0 to 1.0)
    """
    try:
        # Try to convert to numeric
        numeric_a = [float(v) for v in values_a if v is not None and str(v).strip()]
        numeric_b = [float(v) for v in values_b if v is not None and str(v).strip()]

        if not numeric_a or not numeric_b:
            return 0.0

        min_a, max_a = min(numeric_a), max(numeric_a)
        min_b, max_b = min(numeric_b), max(numeric_b)

        # Calculate overlap of ranges
        range_a = max_a - min_a
        range_b = max_b - min_b

        if range_a == 0 and range_b == 0:
            # Both are constant values
            if abs(min_a - min_b) < 0.0001:
                return 1.0
            return 0.0

        if range_a == 0 or range_b == 0:
            return 0.0

        # Calculate overlap
        overlap_min = max(min_a, min_b)
        overlap_max = min(max_a, max_b)

        if overlap_min > overlap_max:
            return 0.0

        overlap_range = overlap_max - overlap_min
        avg_range = (range_a + range_b) / 2

        if avg_range == 0:
            return 0.0

        return min(1.0, overlap_range / avg_range)
    except (ValueError, TypeError):
        # Not numeric columns, return 0
        return 0.0


def calculate_instance_similarity(
    catalog_a: str,
    schema_a: str,
    table_a: str,
    column_a: str,
    catalog_b: str,
    schema_b: str,
    table_b: str,
    column_b: str,
    sample_size: int = DEFAULT_SAMPLE_SIZE,
) -> float:
    """
    Calculate instance-based similarity between two columns.

    Combines multiple metrics:
    - Value overlap (Jaccard similarity)
    - Distribution similarity (frequency-based)
    - Range similarity (for numeric columns)

    Args:
        catalog_a: Source catalog
        schema_a: Source schema
        table_a: Source table
        column_a: Source column
        catalog_b: Target catalog
        schema_b: Target schema
        table_b: Target table
        column_b: Target column
        sample_size: Number of values to sample

    Returns:
        Instance similarity score (0.0 to 1.0)
    """
    try:
        # Sample values from both columns
        values_a = sample_column_values(catalog_a, schema_a, table_a, column_a, sample_size)
        values_b = sample_column_values(catalog_b, schema_b, table_b, column_b, sample_size)

        if not values_a or not values_b:
            return 0.0

        # Calculate different similarity metrics
        overlap_score = calculate_value_overlap(values_a, values_b)
        distribution_score = calculate_distribution_similarity(values_a, values_b)
        range_score = calculate_value_range_similarity(values_a, values_b)

        # Weighted combination
        # Overlap is most important (40%), distribution (35%), range (25%)
        instance_score = 0.40 * overlap_score + 0.35 * distribution_score + 0.25 * range_score

        return min(1.0, max(0.0, instance_score))
    except Exception as exc:
        logger.warning(
            f"Failed to calculate instance similarity for "
            f"{catalog_a}.{schema_a}.{table_a}.{column_a} ↔ "
            f"{catalog_b}.{schema_b}.{table_b}.{column_b}: {exc}",
        )
        return 0.0


def find_instance_matches(
    catalog_a: str,
    schema_a: str,
    table_a: str,
    columns_a: list[str],
    catalog_b: str,
    schema_b: str,
    table_b: str,
    columns_b: list[str],
    threshold: float = 0.6,
    sample_size: int = DEFAULT_SAMPLE_SIZE,
) -> list[dict[str, Any]]:
    """
    Find column matches based on instance (data content) analysis.

    Args:
        catalog_a: Source catalog
        schema_a: Source schema
        table_a: Source table
        columns_a: Source column names
        catalog_b: Target catalog
        schema_b: Target schema
        table_b: Target table
        columns_b: Target column names
        threshold: Minimum instance similarity threshold
        sample_size: Number of values to sample per column

    Returns:
        List of match dictionaries with instance-based confidence scores
    """
    matches = []
    used_target_cols = set()

    for col_a in columns_a:
        best_match = None
        best_score = 0.0

        for col_b in columns_b:
            if col_b in used_target_cols:
                continue

            # Calculate instance similarity
            instance_score = calculate_instance_similarity(
                catalog_a,
                schema_a,
                table_a,
                col_a,
                catalog_b,
                schema_b,
                table_b,
                col_b,
                sample_size,
            )

            if instance_score > best_score:
                best_score = instance_score
                best_match = col_b

        if best_match and best_score >= threshold:
            matches.append(
                {
                    "source_col": col_a,
                    "target_col": best_match,
                    "confidence": round(best_score, 3),
                    "match_type": "instance",
                },
            )
            used_target_cols.add(best_match)

    return matches
