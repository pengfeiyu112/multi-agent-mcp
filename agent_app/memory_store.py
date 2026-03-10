"""Persistent memory store for agent apps.

Design goals:
- local-first and dependency-light
- small but practical schema for interview/demo use
- supports selective reads/writes rather than dumping all recents into context
"""

from __future__ import annotations

import os
import sqlite3
import time
from dataclasses import dataclass
from typing import Optional


@dataclass
class MemoryItem:
    namespace: str
    key: str
    value: str
    value_type: str
    source: str
    updated_at: float


class SqliteMemoryStore:
    def __init__(self, db_path: str):
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _ensure_column(self, conn: sqlite3.Connection, column: str, ddl: str) -> None:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(memories);").fetchall()}
        if column not in cols:
            conn.execute(f"ALTER TABLE memories ADD COLUMN {ddl};")

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    namespace TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    value_type TEXT NOT NULL DEFAULT 'fact',
                    source TEXT NOT NULL DEFAULT 'system',
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (namespace, key)
                );
                """
            )
            self._ensure_column(conn, "value_type", "value_type TEXT NOT NULL DEFAULT 'fact'")
            self._ensure_column(conn, "source", "source TEXT NOT NULL DEFAULT 'system'")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_memories_updated_at ON memories(namespace, updated_at DESC);"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_memories_source ON memories(namespace, source, updated_at DESC);"
            )

    def upsert(
        self,
        namespace: str,
        key: str,
        value: str,
        *,
        value_type: str = "fact",
        source: str = "system",
    ) -> None:
        now = time.time()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO memories(namespace, key, value, value_type, source, updated_at)
                VALUES(?, ?, ?, ?, ?, ?)
                ON CONFLICT(namespace, key)
                DO UPDATE SET
                    value=excluded.value,
                    value_type=excluded.value_type,
                    source=excluded.source,
                    updated_at=excluded.updated_at;
                """,
                (namespace, key, value, value_type, source, now),
            )

    def get(self, namespace: str, key: str) -> Optional[MemoryItem]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT namespace, key, value, value_type, source, updated_at FROM memories WHERE namespace=? AND key=?;",
                (namespace, key),
            ).fetchone()
        if not row:
            return None
        return MemoryItem(*row)

    def recent(self, namespace: str, limit: int = 20, source: str | None = None) -> list[MemoryItem]:
        query = (
            "SELECT namespace, key, value, value_type, source, updated_at "
            "FROM memories WHERE namespace=?"
        )
        params: list[object] = [namespace]
        if source:
            query += " AND source=?"
            params.append(source)
        query += " ORDER BY updated_at DESC LIMIT ?;"
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [MemoryItem(*r) for r in rows]

    def search(self, namespace: str, query: str, limit: int = 10) -> list[MemoryItem]:
        like = f"%{query}%"
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT namespace, key, value, value_type, source, updated_at
                FROM memories
                WHERE namespace=? AND (key LIKE ? OR value LIKE ?)
                ORDER BY updated_at DESC
                LIMIT ?;
                """,
                (namespace, like, like, limit),
            ).fetchall()
        return [MemoryItem(*r) for r in rows]

    def clear_namespace(self, namespace: str) -> int:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM memories WHERE namespace=?;", (namespace,))
            return cur.rowcount or 0
