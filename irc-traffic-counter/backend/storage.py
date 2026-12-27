"""SQLite WAL-mode persistence layer for IRC traffic surveys and vehicle crossings."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .irc_standards import IRC_CLASS_BY_CODE

DEFAULT_LINES: list[dict[str, Any]] = [
    {
        "id": "line-1",
        "name": "Main Screenline",
        "x1": 0.08,
        "y1": 0.5,
        "x2": 0.92,
        "y2": 0.5,
        "flip_direction": False,
    }
]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class SurveyStore:
    """Thread-safe SQLite store (WAL mode) for surveys, checkpoints, and crossings."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(
            str(self.db_path),
            check_same_thread=False,
            timeout=30.0,
        )
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA synchronous=NORMAL;")
            self._conn.execute("PRAGMA foreign_keys=ON;")
            self._conn.execute("PRAGMA busy_timeout=5000;")
            self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS surveys (
                id TEXT PRIMARY KEY,
                name TEXT,
                location TEXT,
                irc_standard TEXT,
                video_paths_json TEXT,
                start_time_iso TEXT,
                direction_up_label TEXT,
                direction_down_label TEXT,
                lines_json TEXT,
                model_name TEXT,
                custom_weights TEXT,
                frame_stride INTEGER,
                status TEXT,
                error_message TEXT,
                checkpoint_video_index INTEGER,
                checkpoint_frame INTEGER,
                elapsed_video_sec REAL,
                total_frames_processed INTEGER,
                total_frames_estimated INTEGER,
                processing_fps REAL,
                output_dir TEXT,
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS crossings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                survey_id TEXT,
                video_file TEXT,
                video_index INTEGER,
                frame_number INTEGER,
                video_offset_sec REAL,
                event_time_iso TEXT,
                track_id INTEGER,
                line_name TEXT,
                direction TEXT,
                irc_class TEXT,
                original_class TEXT,
                raw_label TEXT,
                confidence REAL,
                qc_verified INTEGER DEFAULT 0,
                crop_path TEXT,
                created_at TEXT,
                UNIQUE(survey_id, video_index, track_id, line_name)
            );

            CREATE INDEX IF NOT EXISTS idx_crossings_survey_time
                ON crossings(survey_id, event_time_iso);
            CREATE INDEX IF NOT EXISTS idx_crossings_survey_class
                ON crossings(survey_id, irc_class);
            CREATE INDEX IF NOT EXISTS idx_crossings_survey_dir
                ON crossings(survey_id, direction);
            """
        )
        self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    @staticmethod
    def _deserialize_survey(row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        data = dict(row)
        try:
            data["video_paths"] = json.loads(data.get("video_paths_json") or "[]")
        except json.JSONDecodeError:
            data["video_paths"] = []
        try:
            data["lines"] = json.loads(data.get("lines_json") or "[]")
        except json.JSONDecodeError:
            data["lines"] = []
        return data

    def create_survey(
        self,
        name: str,
        location: str,
        irc_standard: str,
        video_paths: list[str],
        start_time_iso: str,
        direction_up_label: str = "Up (Dir A)",
        direction_down_label: str = "Down (Dir B)",
        model_name: str = "auto",
        custom_weights: str | None = None,
        frame_stride: int = 2,
        output_dir: str | None = None,
    ) -> dict[str, Any]:
        survey_id = uuid.uuid4().hex[:12]
        now = _utc_now_iso()
        video_paths_json = json.dumps(list(video_paths or []))
        lines_json = json.dumps(DEFAULT_LINES)
        std = (irc_standard or "IRC64_1990").strip().upper()
        stride = max(1, int(frame_stride or 1))

        with self._lock:
            self._conn.execute(
                """
                INSERT INTO surveys (
                    id, name, location, irc_standard, video_paths_json, start_time_iso,
                    direction_up_label, direction_down_label, lines_json,
                    model_name, custom_weights, frame_stride,
                    status, error_message,
                    checkpoint_video_index, checkpoint_frame, elapsed_video_sec,
                    total_frames_processed, total_frames_estimated, processing_fps,
                    output_dir, created_at, updated_at
                ) VALUES (
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?,
                    ?, ?,
                    ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?
                )
                """,
                (
                    survey_id,
                    name,
                    location,
                    std,
                    video_paths_json,
                    start_time_iso,
                    direction_up_label,
                    direction_down_label,
                    lines_json,
                    model_name,
                    custom_weights,
                    stride,
                    "created",
                    None,
                    0,
                    0,
                    0.0,
                    0,
                    0,
                    0.0,
                    output_dir,
                    now,
                    now,
                ),
            )
            self._conn.commit()
            created = self.get_survey(survey_id)
            assert created is not None
            return created

    def list_surveys(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM surveys ORDER BY created_at DESC, rowid DESC"
            ).fetchall()
            return [s for r in rows if (s := self._deserialize_survey(r)) is not None]

    def get_survey(self, survey_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM surveys WHERE id = ?",
                (survey_id,),
            ).fetchone()
            return self._deserialize_survey(row)

    def update_survey_status(
        self,
        survey_id: str,
        status: str,
        error: str | None = None,
    ) -> None:
        now = _utc_now_iso()
        with self._lock:
            self._conn.execute(
                """
                UPDATE surveys
                SET status = ?, error_message = ?, updated_at = ?
                WHERE id = ?
                """,
                (status, error, now, survey_id),
            )
            self._conn.commit()

    def save_lines(
        self,
        survey_id: str,
        lines: list[dict[str, Any]],
        direction_up_label: str | None = None,
        direction_down_label: str | None = None,
    ) -> dict[str, Any] | None:
        now = _utc_now_iso()
        lines_json = json.dumps(list(lines or []))
        with self._lock:
            existing = self.get_survey(survey_id)
            if existing is None:
                return None
            up_label = (
                direction_up_label
                if direction_up_label is not None
                else existing["direction_up_label"]
            )
            down_label = (
                direction_down_label
                if direction_down_label is not None
                else existing["direction_down_label"]
            )
            self._conn.execute(
                """
                UPDATE surveys
                SET lines_json = ?,
                    direction_up_label = ?,
                    direction_down_label = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (lines_json, up_label, down_label, now, survey_id),
            )
            self._conn.commit()
            return self.get_survey(survey_id)

    def save_checkpoint(
        self,
        survey_id: str,
        video_index: int,
        frame_number: int,
        elapsed_video_sec: float,
        total_frames_processed: int,
        total_frames_estimated: int,
        fps: float,
    ) -> None:
        now = _utc_now_iso()
        with self._lock:
            self._conn.execute(
                """
                UPDATE surveys
                SET checkpoint_video_index = ?,
                    checkpoint_frame = ?,
                    elapsed_video_sec = ?,
                    total_frames_processed = ?,
                    total_frames_estimated = ?,
                    processing_fps = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    int(video_index),
                    int(frame_number),
                    float(elapsed_video_sec),
                    int(total_frames_processed),
                    int(total_frames_estimated),
                    float(fps),
                    now,
                    survey_id,
                ),
            )
            self._conn.commit()

    def add_crossing(
        self,
        survey_id: str,
        video_file: str,
        video_index: int,
        frame_number: int,
        video_offset_sec: float,
        event_time_iso: str,
        track_id: int,
        line_name: str,
        direction: str,
        irc_class: str,
        raw_label: str,
        confidence: float,
        crop_path: str | None = None,
    ) -> int | None:
        now = _utc_now_iso()
        norm_dir = "UP" if str(direction).strip().upper() == "UP" else "DOWN"
        norm_class = str(irc_class).strip().upper()
        if norm_class not in IRC_CLASS_BY_CODE:
            norm_class = "CAR_JEEP"

        with self._lock:
            cur = self._conn.execute(
                """
                INSERT OR IGNORE INTO crossings (
                    survey_id, video_file, video_index, frame_number, video_offset_sec,
                    event_time_iso, track_id, line_name, direction,
                    irc_class, original_class, raw_label, confidence,
                    qc_verified, crop_path, created_at
                ) VALUES (
                    ?, ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    0, ?, ?
                )
                """,
                (
                    survey_id,
                    video_file,
                    int(video_index),
                    int(frame_number),
                    float(video_offset_sec),
                    event_time_iso,
                    int(track_id),
                    line_name,
                    norm_dir,
                    norm_class,
                    norm_class,
                    raw_label,
                    float(confidence),
                    crop_path,
                    now,
                ),
            )
            self._conn.commit()
            if cur.rowcount == 0:
                return None
            return int(cur.lastrowid) if cur.lastrowid is not None else None

    def list_crossings(
        self,
        survey_id: str,
        limit: int = 50,
        offset: int = 0,
        irc_class: str | None = None,
        direction: str | None = None,
    ) -> dict[str, Any]:
        clauses = ["survey_id = ?"]
        params: list[Any] = [survey_id]

        if irc_class:
            clauses.append("irc_class = ?")
            params.append(irc_class.strip().upper())
        if direction:
            clauses.append("direction = ?")
            params.append(direction.strip().upper())

        where_sql = " AND ".join(clauses)
        safe_limit = max(1, int(limit))
        safe_offset = max(0, int(offset))

        with self._lock:
            total_row = self._conn.execute(
                f"SELECT COUNT(*) AS cnt FROM crossings WHERE {where_sql}",
                params,
            ).fetchone()
            total = int(total_row["cnt"]) if total_row else 0

            rows = self._conn.execute(
                f"""
                SELECT * FROM crossings
                WHERE {where_sql}
                ORDER BY id DESC
                LIMIT ? OFFSET ?
                """,
                [*params, safe_limit, safe_offset],
            ).fetchall()

            return {
                "total": total,
                "items": [dict(r) for r in rows],
            }

    def get_all_crossings(self, survey_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT * FROM crossings
                WHERE survey_id = ?
                ORDER BY event_time_iso ASC, video_index ASC, frame_number ASC, id ASC
                """,
                (survey_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def update_crossing_class(
        self,
        survey_id: str,
        crossing_id: int,
        new_irc_class: str,
    ) -> dict[str, Any] | None:
        norm_class = (new_irc_class or "").strip().upper()
        if norm_class not in IRC_CLASS_BY_CODE:
            raise ValueError(f"Invalid IRC class '{new_irc_class}'. Must be one of {sorted(IRC_CLASS_BY_CODE)}")

        with self._lock:
            cur = self._conn.execute(
                """
                UPDATE crossings
                SET irc_class = ?, qc_verified = 1
                WHERE id = ? AND survey_id = ?
                """,
                (norm_class, int(crossing_id), survey_id),
            )
            self._conn.commit()
            if cur.rowcount == 0:
                return None
            row = self._conn.execute(
                "SELECT * FROM crossings WHERE id = ? AND survey_id = ?",
                (int(crossing_id), survey_id),
            ).fetchone()
            return dict(row) if row is not None else None
