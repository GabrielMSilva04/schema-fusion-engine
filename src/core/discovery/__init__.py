"""Discovery modules for SchemaFusion."""

from src.core.discovery.discovery import (
    get_table_info,
    list_catalogs,
    list_schemas,
    list_tables,
)

__all__ = [
    "list_catalogs",
    "list_schemas",
    "list_tables",
    "get_table_info",
]
