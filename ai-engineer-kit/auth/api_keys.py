"""Free, self-hosted API Key Manager (CSPRNG + SHA-256 + SQLite WAL + Scopes + Rate Limiting).

Follows Stripe/GitHub/OpenAI best practices:
- Generates 256-bit random keys with readable prefixes (e.g., `mk_live_<token>`).
- Never stores raw keys in the database — stores only the SHA-256 digest.
- Validates keys with constant-time comparison (`hmac.compare_digest`).
- Supports scopes, expiration, usage tracking, revocation, rotation, and per-minute rate limits.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any


class APIKeyError(Exception):
    """Base error for API key verification failures."""

    def __init__(self, message: str, status_code: int = 401) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class VerifiedKey:
    key_id: str
    name: str
    owner: str
    key_prefix: str
    scopes: list[str]
    rate_limit_per_min: int
    remaining_this_min: int
    usage_count: int


def hash_api_key(raw_key: str) -> str:
    """Return SHA-256 hex digest of a high-entropy API key."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def generate_api_key(prefix: str = "mk_live") -> tuple[str, str, str]:
    """Generate `(raw_key, key_prefix, key_hash)` using 256-bit CSPRNG entropy."""
    clean_prefix = prefix.strip().rstrip("_") or "mk_live"
    token = secrets.token_urlsafe(32)
    raw_key = f"{clean_prefix}_{token}"
    short_prefix = f"{clean_prefix}_{token[:6]}"
    return raw_key, short_prefix, hash_api_key(raw_key)


class APIKeyStore:
    """Zero-dependency SQLite-backed API key store with in-memory sliding-window rate limits."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        default_path = Path(__file__).resolve().parent / "api_keys.db"
        self.db_path = Path(db_path) if db_path is not None else default_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._windows: dict[str, deque[float]] = {}
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS api_keys (
                    key_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    owner TEXT NOT NULL,
                    key_prefix TEXT NOT NULL,
                    key_hash TEXT NOT NULL UNIQUE,
                    scopes_json TEXT NOT NULL,
                    rate_limit_per_min INTEGER NOT NULL DEFAULT 60,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    expires_at TEXT,
                    revoked_at TEXT,
                    last_used_at TEXT,
                    usage_count INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.commit()

    def create_key(
        self,
        name: str,
        owner: str = "default",
        scopes: list[str] | None = None,
        prefix: str = "mk_live",
        rate_limit_per_min: int = 60,
        expires_in_days: int | None = None,
    ) -> dict[str, Any]:
        if not name.strip():
            raise ValueError("name must not be empty")
        if rate_limit_per_min < 1:
            raise ValueError("rate_limit_per_min must be >= 1")

        clean_scopes = sorted({s.strip() for s in (scopes or ["app:read"]) if s.strip()})
        key_id = f"key_{uuid.uuid4().hex[:12]}"
        raw_key, key_prefix, key_hash = generate_api_key(prefix=prefix)
        now = datetime.now(UTC)
        expires_at = (
            (now + timedelta(days=expires_in_days)).isoformat()
            if expires_in_days is not None
            else None
        )

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO api_keys (
                    key_id, name, owner, key_prefix, key_hash, scopes_json,
                    rate_limit_per_min, is_active, created_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (
                    key_id,
                    name.strip(),
                    owner.strip() or "default",
                    key_prefix,
                    key_hash,
                    json.dumps(clean_scopes),
                    rate_limit_per_min,
                    now.isoformat(),
                    expires_at,
                ),
            )
            conn.commit()

        return {
            "key_id": key_id,
            "api_key": raw_key,
            "note": "Copy api_key now — it is hashed with SHA-256 and will NOT be shown again.",
            "name": name.strip(),
            "owner": owner.strip() or "default",
            "key_prefix": key_prefix,
            "scopes": clean_scopes,
            "rate_limit_per_min": rate_limit_per_min,
            "created_at": now.isoformat(),
            "expires_at": expires_at,
        }

    def list_keys(self, owner: str | None = None) -> list[dict[str, Any]]:
        query = (
            "SELECT key_id, name, owner, key_prefix, scopes_json, rate_limit_per_min, "
            "is_active, created_at, expires_at, revoked_at, last_used_at, usage_count "
            "FROM api_keys"
        )
        params: tuple[Any, ...] = ()
        if owner:
            query += " WHERE owner = ?"
            params = (owner.strip(),)
        query += " ORDER BY created_at DESC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        return [
            {
                "key_id": row["key_id"],
                "name": row["name"],
                "owner": row["owner"],
                "key_prefix": row["key_prefix"],
                "scopes": json.loads(row["scopes_json"]),
                "rate_limit_per_min": row["rate_limit_per_min"],
                "is_active": bool(row["is_active"]),
                "created_at": row["created_at"],
                "expires_at": row["expires_at"],
                "revoked_at": row["revoked_at"],
                "last_used_at": row["last_used_at"],
                "usage_count": row["usage_count"],
            }
            for row in rows
        ]

    def verify_key(self, raw_key: str, required_scope: str | None = None) -> VerifiedKey:
        candidate = raw_key.strip()
        if not candidate:
            raise APIKeyError("Missing API key.", status_code=401)

        candidate_hash = hash_api_key(candidate)
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM api_keys WHERE key_hash = ?",
                (candidate_hash,),
            ).fetchone()

        if row is None or not hmac.compare_digest(str(row["key_hash"]), candidate_hash):
            raise APIKeyError("Invalid API key.", status_code=401)
        if not row["is_active"]:
            raise APIKeyError("API key has been revoked.", status_code=401)

        if row["expires_at"]:
            exp = datetime.fromisoformat(str(row["expires_at"]))
            if datetime.now(UTC) >= exp:
                raise APIKeyError("API key has expired.", status_code=401)

        scopes: list[str] = json.loads(row["scopes_json"])
        if required_scope and required_scope not in scopes and "*" not in scopes:
            raise APIKeyError(f"Missing required scope: {required_scope}", status_code=403)

        key_id = str(row["key_id"])
        limit = int(row["rate_limit_per_min"])
        remaining = self._consume_rate_limit(key_id, limit)

        now_iso = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            conn.execute(
                "UPDATE api_keys SET last_used_at = ?, usage_count = usage_count + 1 WHERE key_id = ?",
                (now_iso, key_id),
            )
            conn.commit()
            usage_count = int(
                conn.execute("SELECT usage_count FROM api_keys WHERE key_id = ?", (key_id,)).fetchone()[0]
            )

        return VerifiedKey(
            key_id=key_id,
            name=str(row["name"]),
            owner=str(row["owner"]),
            key_prefix=str(row["key_prefix"]),
            scopes=scopes,
            rate_limit_per_min=limit,
            remaining_this_min=remaining,
            usage_count=usage_count,
        )

    def _consume_rate_limit(self, key_id: str, limit_per_min: int) -> int:
        now = time.monotonic()
        cutoff = now - 60.0
        with self._lock:
            dq = self._windows.setdefault(key_id, deque())
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= limit_per_min:
                raise APIKeyError(
                    f"Rate limit exceeded ({limit_per_min}/min). Retry in a few seconds.",
                    status_code=429,
                )
            dq.append(now)
            return max(0, limit_per_min - len(dq))

    def revoke_key(self, key_id: str) -> dict[str, Any]:
        now_iso = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE api_keys SET is_active = 0, revoked_at = ? WHERE key_id = ? AND is_active = 1",
                (now_iso, key_id),
            )
            conn.commit()
        if cur.rowcount == 0:
            raise APIKeyError(f"Active API key '{key_id}' not found.", status_code=404)
        with self._lock:
            self._windows.pop(key_id, None)
        return {"key_id": key_id, "revoked": True, "revoked_at": now_iso}

    def rotate_key(self, key_id: str, prefix: str | None = None) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT name, owner, key_prefix, scopes_json, rate_limit_per_min FROM api_keys WHERE key_id = ? AND is_active = 1",
                (key_id,),
            ).fetchone()
        if row is None:
            raise APIKeyError(f"Active API key '{key_id}' not found.", status_code=404)

        inferred_prefix = prefix or "_".join(str(row["key_prefix"]).split("_")[:-1]) or "mk_live"
        self.revoke_key(key_id)
        new_key = self.create_key(
            name=str(row["name"]),
            owner=str(row["owner"]),
            scopes=json.loads(row["scopes_json"]),
            prefix=inferred_prefix,
            rate_limit_per_min=int(row["rate_limit_per_min"]),
        )
        new_key["rotated_from"] = key_id
        return new_key
