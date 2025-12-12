"""
Verification script for SchemaFusion <-> Trino connectivity.

This script connects to the Trino coordinator and runs `SHOW CATALOGS`
to ensure that the configured catalogs (e.g. Postgres and MongoDB)
are visible to the query engine.
"""

from __future__ import annotations

import sys
from collections.abc import Iterable

import trino
from trino.dbapi import Connection


def get_trino_connection(
    host: str = "localhost",
    port: int = 8080,
    user: str = "schemafusion-check",
    catalog: str | None = None,
    schema: str | None = None,
) -> Connection:
    return trino.dbapi.connect(
        host=host,
        port=port,
        user=user,
        catalog=catalog,
        schema=schema,
    )


def show_catalogs(conn: Connection) -> Iterable[str]:
    cur = conn.cursor()
    cur.execute("SHOW CATALOGS")
    rows = cur.fetchall()
    return [row[0] for row in rows]


def main() -> int:
    try:
        conn = get_trino_connection()
        catalogs = list(show_catalogs(conn))
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR] Failed to query Trino catalogs: {exc}", file=sys.stderr)
        return 1

    print("[INFO] Trino catalogs visible to SchemaFusion:")
    for name in catalogs:
        print(f" - {name}")

    expected = {"postgres", "mongo"}
    missing = expected.difference(catalogs)

    if missing:
        print(f"[WARN] Missing expected catalogs: {', '.join(sorted(missing))}")
        return 2

    print("[OK] Fusion is working: Trino sees both Postgres and Mongo catalogs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
