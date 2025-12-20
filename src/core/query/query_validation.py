"""Enhanced query validation with whitelisting and complexity limits."""

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


class QueryValidationError(Exception):
    """Exception raised when query validation fails."""

    pass


def validate_sql(sql: str) -> tuple[bool, str]:
    """
    Validate SQL statement before execution.

    Performs basic syntax checks and security validations.
    This is a simpler validation than validate_query().
    Allows CREATE VIEW and DROP VIEW for fusion view management.

    Args:
        sql: SQL statement to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not sql or not sql.strip():
        return False, "SQL statement is empty"

    sql_upper = sql.upper().strip()

    # Check for dangerous operations
    dangerous_keywords = [
        "DROP DATABASE",
        "DROP SCHEMA",
        "TRUNCATE",
        "DELETE FROM",
        "UPDATE",
        "INSERT INTO",
        "ALTER TABLE",
        "CREATE TABLE",
    ]

    # Allow CREATE VIEW and DROP VIEW (these are expected for fusion views)
    is_view_statement = sql_upper.startswith("CREATE VIEW") or sql_upper.startswith("DROP VIEW")

    if is_view_statement:
        # Additional validation for CREATE VIEW
        if sql_upper.startswith("CREATE VIEW"):
            # Check for basic structure
            if "AS" not in sql_upper:
                return False, "CREATE VIEW must contain AS clause"
            if "SELECT" not in sql_upper:
                return False, "CREATE VIEW must contain SELECT statement"
    else:
        # Check for dangerous operations (only for non-view statements)
        for keyword in dangerous_keywords:
            if keyword in sql_upper:
                return False, f"SQL contains dangerous operation: {keyword}"

    # Check for balanced parentheses (for all statements)
    if sql.count("(") != sql.count(")"):
        return False, "SQL has unbalanced parentheses"

    return True, ""


def analyze_query_complexity(sql: str) -> dict[str, Any]:
    """
    Analyze SQL query complexity.

    Args:
        sql: SQL query to analyze

    Returns:
        Dictionary with complexity metrics
    """
    sql_upper = sql.upper().strip()

    # Count JOINs (including LEFT JOIN, RIGHT JOIN, INNER JOIN, etc.)
    join_count = len(re.findall(r"\bJOIN\b", sql_upper))

    # Count subqueries (SELECT statements within parentheses)
    subquery_count = len(re.findall(r"\(\s*SELECT\s+", sql_upper, re.IGNORECASE))

    # Count UNION operations
    union_count = len(re.findall(r"\bUNION\s+(?:ALL\s+)?SELECT\b", sql_upper))

    # Count tables (FROM and JOIN clauses)
    from_tables = len(re.findall(r"\bFROM\s+(\w+(?:\.\w+)?(?:\.\w+)?)", sql_upper))
    join_tables = len(re.findall(r"\bJOIN\s+(\w+(?:\.\w+)?(?:\.\w+)?)", sql_upper))
    table_count = from_tables + join_tables

    # Count WHERE conditions (approximate)
    where_count = len(re.findall(r"\bWHERE\s+", sql_upper))
    and_count = len(re.findall(r"\bAND\s+", sql_upper))
    or_count = len(re.findall(r"\bOR\s+", sql_upper))
    condition_count = where_count + and_count + or_count

    # Query length
    query_length = len(sql)

    return {
        "join_count": join_count,
        "subquery_count": subquery_count,
        "union_count": union_count,
        "table_count": table_count,
        "condition_count": condition_count,
        "query_length": query_length,
    }


def validate_query_whitelist(
    sql: str, allowed_operations: list[str] | None = None
) -> tuple[bool, str]:
    """
    Validate that query only contains whitelisted operations.

    Args:
        sql: SQL query to validate
        allowed_operations: List of allowed SQL operations (default: ["SELECT"])

    Returns:
        Tuple of (is_valid, error_message)
    """
    if allowed_operations is None:
        allowed_operations = ["SELECT"]

    sql_upper = sql.upper().strip()

    # Check if query starts with an allowed operation
    for operation in allowed_operations:
        if sql_upper.startswith(operation):
            return True, ""

    return False, f"Query must start with one of: {', '.join(allowed_operations)}"


def validate_query_complexity(
    sql: str,
    max_joins: int | None = None,
    max_subqueries: int | None = None,
    max_unions: int | None = None,
    max_tables: int | None = None,
    max_query_length: int | None = None,
) -> tuple[bool, str]:
    """
    Validate query complexity limits.

    Args:
        sql: SQL query to validate
        max_joins: Maximum number of JOINs allowed
        max_subqueries: Maximum number of subqueries allowed
        max_unions: Maximum number of UNION operations allowed
        max_tables: Maximum number of tables allowed
        max_query_length: Maximum query length in characters

    Returns:
        Tuple of (is_valid, error_message)
    """
    complexity = analyze_query_complexity(sql)

    # Check JOIN limit
    if max_joins is not None and complexity["join_count"] > max_joins:
        return (
            False,
            f"Query exceeds maximum JOIN count ({max_joins}): {complexity['join_count']} JOINs found",
        )

    # Check subquery limit
    if max_subqueries is not None and complexity["subquery_count"] > max_subqueries:
        return (
            False,
            f"Query exceeds maximum subquery count ({max_subqueries}): {complexity['subquery_count']} subqueries found",
        )

    # Check UNION limit
    if max_unions is not None and complexity["union_count"] > max_unions:
        return (
            False,
            f"Query exceeds maximum UNION count ({max_unions}): {complexity['union_count']} UNIONs found",
        )

    # Check table limit
    if max_tables is not None and complexity["table_count"] > max_tables:
        return (
            False,
            f"Query exceeds maximum table count ({max_tables}): {complexity['table_count']} tables found",
        )

    # Check query length limit
    if max_query_length is not None and complexity["query_length"] > max_query_length:
        return (
            False,
            f"Query exceeds maximum length ({max_query_length}): {complexity['query_length']} characters",
        )

    return True, ""


def validate_query(
    sql: str,
    require_select: bool = True,
    max_joins: int | None = None,
    max_subqueries: int | None = None,
    max_unions: int | None = None,
    max_tables: int | None = None,
    max_query_length: int | None = None,
) -> tuple[bool, str]:
    """
    Comprehensive query validation with whitelisting and complexity checks.

    Args:
        sql: SQL query to validate
        require_select: Whether to require SELECT operations only
        max_joins: Maximum number of JOINs allowed
        max_subqueries: Maximum number of subqueries allowed
        max_unions: Maximum number of UNION operations allowed
        max_tables: Maximum number of tables allowed
        max_query_length: Maximum query length in characters

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not sql or not sql.strip():
        return False, "SQL statement is empty"

    # Whitelist validation
    if require_select:
        is_valid, error_msg = validate_query_whitelist(
            sql, allowed_operations=["SELECT", "SHOW", "DESCRIBE", "EXPLAIN"]
        )
        if not is_valid:
            return False, error_msg

    # Complexity validation
    is_valid, error_msg = validate_query_complexity(
        sql,
        max_joins=max_joins,
        max_subqueries=max_subqueries,
        max_unions=max_unions,
        max_tables=max_tables,
        max_query_length=max_query_length,
    )
    if not is_valid:
        return False, error_msg

    return True, ""
