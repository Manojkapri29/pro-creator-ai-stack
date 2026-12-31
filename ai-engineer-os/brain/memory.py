"""Persistent Brain Memory backed by SQLite WAL + FTS5 full-text search."""

from __future__ import annotations

import re
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_WORD_RE = re.compile(r"[a-zA-Z0-9_]+")


def _safe_fts_query(raw: str) -> str:
    tokens = _WORD_RE.findall(raw.strip())
    if not tokens:
        return ""
    return " OR ".join(f'"{tok}"*' for tok in tokens[:12])


class BrainStore:
    """Stores architecture decisions, notes, code patterns, bugs fixed, and mission logs."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        default_path = Path(__file__).resolve().parent.parent / "data" / "ai_os_brain.db"
        self.db_path = Path(db_path) if db_path is not None else default_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    kind TEXT NOT NULL DEFAULT 'note',
                    tags TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                    id UNINDEXED,
                    title,
                    content,
                    tags
                )
                """
            )
            conn.commit()

    def remember(
        self,
        title: str,
        content: str,
        kind: str = "note",
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        clean_title = title.strip()
        clean_content = content.strip()
        if not clean_title or not clean_content:
            raise ValueError("title and content must not be empty")

        mem_id = f"mem_{uuid.uuid4().hex[:10]}"
        clean_kind = kind.strip().lower() or "note"
        clean_tags = ", ".join(sorted({t.strip().lower() for t in (tags or []) if t.strip()}))
        created_at = datetime.now(UTC).isoformat()

        with self._connect() as conn:
            conn.execute(
                "INSERT INTO memories (id, title, content, kind, tags, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (mem_id, clean_title, clean_content, clean_kind, clean_tags, created_at),
            )
            conn.execute(
                "INSERT INTO memories_fts (id, title, content, tags) VALUES (?, ?, ?, ?)",
                (mem_id, clean_title, clean_content, clean_tags),
            )
            conn.commit()

        return {
            "id": mem_id,
            "title": clean_title,
            "content": clean_content,
            "kind": clean_kind,
            "tags": [t.strip() for t in clean_tags.split(",") if t.strip()],
            "created_at": created_at,
        }

    def recall(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        bounded = max(1, min(limit, 50))
        fts_q = _safe_fts_query(query)
        if not fts_q:
            return self.list_memories(limit=bounded)

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT m.id, m.title, m.content, m.kind, m.tags, m.created_at,
                       bm25(memories_fts) AS rank
                FROM memories_fts
                JOIN memories m ON m.id = memories_fts.id
                WHERE memories_fts MATCH ?
                ORDER BY rank
                LIMIT ?
                """,
                (fts_q, bounded),
            ).fetchall()

        return [self._row_to_dict(r) for r in rows]

    def list_memories(self, kind: str | None = None, limit: int = 25) -> list[dict[str, Any]]:
        bounded = max(1, min(limit, 100))
        sql = "SELECT id, title, content, kind, tags, created_at FROM memories"
        params: list[Any] = []
        if kind and kind.strip():
            sql += " WHERE kind = ?"
            params.append(kind.strip().lower())
        sql += " ORDER BY created_at DESC LIMIT ?"
        params.append(bounded)

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def forget(self, mem_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM memories WHERE id = ?", (mem_id,))
            conn.execute("DELETE FROM memories_fts WHERE id = ?", (mem_id,))
            conn.commit()
        return cur.rowcount > 0

    def stats(self) -> dict[str, Any]:
        with self._connect() as conn:
            total = int(conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0])
            by_kind = {
                str(r["kind"]): int(r["cnt"])
                for r in conn.execute("SELECT kind, COUNT(*) AS cnt FROM memories GROUP BY kind").fetchall()
            }
        return {"total_memories": total, "by_kind": by_kind}

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": str(row["id"]),
            "title": str(row["title"]),
            "content": str(row["content"]),
            "kind": str(row["kind"]),
            "tags": [t.strip() for t in str(row["tags"]).split(",") if t.strip()],
            "created_at": str(row["created_at"]),
        }
