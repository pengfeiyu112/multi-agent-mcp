"""A tiny persistent memory store for agent apps.

Goal: provide an interview-friendly, local-first long-term memory that is
independent of any specific vector DB.

This is intentionally simple:
- SQLite KV store with namespaces
- Upsert + recency ordering

You can later swap this with an external MCP memory service.
"""

from __future__ import annotations

import os
import sqlite3
import time
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class MemoryItem:
    namespace: str
    key: str
    value: str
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

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    namespace TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (namespace, key)
                );
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_memories_updated_at ON memories(updated_at DESC);"
            )

    def upsert(self, namespace: str, key: str, value: str) -> None:
        now = time.time()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO memories(namespace, key, value, updated_at)
                VALUES(?, ?, ?, ?)
                ON CONFLICT(namespace, key)
                DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at;
                """,
                (namespace, key, value, now),
            )

    def get(self, namespace: str, key: str) -> Optional[MemoryItem]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT namespace, key, value, updated_at FROM memories WHERE namespace=? AND key=?;",
                (namespace, key),
            ).fetchone()
        if not row:
            return None
        return MemoryItem(*row)

    def recent(self, namespace: str, limit: int = 20) -> list[MemoryItem]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT namespace, key, value, updated_at
                FROM memories
                WHERE namespace=?
                ORDER BY updated_at DESC
                LIMIT ?;
                """,
                (namespace, limit),
            ).fetchall()
        return [MemoryItem(*r) for r in rows]
