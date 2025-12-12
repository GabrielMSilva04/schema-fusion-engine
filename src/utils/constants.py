"""Constants used across SchemaFusion Engine."""

# Common ID column patterns for join key detection
ID_PATTERNS = [
    r"^id$",
    r"^_id$",
    r"^.*_id$",
    r"^.*id$",
    r"^uuid$",
    r"^.*_uuid$",
    r"^key$",
    r"^.*_key$",
    r"^pk$",
    r"^.*_pk$",
]

# Type compatibility groups for schema matching
TYPE_COMPATIBILITY: dict[str, list[str]] = {
    "numeric": ["integer", "bigint", "smallint", "tinyint", "decimal", "double", "real"],
    "string": ["varchar", "char", "varbinary", "json"],
    "date": ["date", "timestamp", "time"],
    "boolean": ["boolean"],
}

