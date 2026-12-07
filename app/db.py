"""SQLite persistence for investigations.

Simple structured storage per Sec. 17.1 -- no separate database server
needed for V1. Schema mirrors the Data Model in Sec. 19.
"""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

DB_PATH = os.environ.get("TRUSTLENS_DB_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "trustlens.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS investigations (
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL,
    domain TEXT,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL,
    overall_score REAL,
    report_json TEXT
);
"""


@contextmanager
def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


def save_investigation(investigation_id: str, url: str, domain: str, status: str, overall_score: float, report_dict: dict) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO investigations (id, url, domain, created_at, status, overall_score, report_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                investigation_id,
                url,
                domain,
                datetime.now(timezone.utc).isoformat(),
                status,
                overall_score,
                json.dumps(report_dict, default=str),
            ),
        )


def recent_investigations(limit: int = 10):
    with get_connection() as conn:
        cur = conn.execute(
            "SELECT id, url, domain, created_at, status, overall_score FROM investigations "
            "ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        return cur.fetchall()
