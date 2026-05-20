"""
database.py
-----------
SQLite persistence layer for the AI Interview Simulator.

Tables
------
sessions   – one row per interview session
answers    – one row per question/answer pair within a session
reports    – one row per final evaluation report
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "interview_simulator.db"


# ---------------------------------------------------------------------------
# Connection helper
# ---------------------------------------------------------------------------

def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # rows behave like dicts
    conn.execute("PRAGMA journal_mode=WAL") # safer concurrent writes
    return conn


# ---------------------------------------------------------------------------
# Schema initialisation (called once at startup)
# ---------------------------------------------------------------------------

def init_db() -> None:
    """Create tables if they don't already exist."""
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at  TEXT    NOT NULL,
                role        TEXT    NOT NULL,
                interview_type TEXT NOT NULL,
                difficulty  TEXT    NOT NULL,
                resume_text TEXT,
                status      TEXT    NOT NULL DEFAULT 'active'
            );

            CREATE TABLE IF NOT EXISTS answers (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id  INTEGER NOT NULL REFERENCES sessions(id),
                question_no INTEGER NOT NULL,
                question    TEXT    NOT NULL,
                answer      TEXT    NOT NULL,
                score_json  TEXT,               -- JSON with per-criterion scores
                created_at  TEXT    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS reports (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id      INTEGER NOT NULL REFERENCES sessions(id),
                overall_score   REAL,
                strengths       TEXT,           -- JSON list
                weaknesses      TEXT,           -- JSON list
                improvements    TEXT,           -- JSON list
                study_topics    TEXT,           -- JSON list
                full_report_json TEXT,
                created_at      TEXT NOT NULL
            );
        """)


# ---------------------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------------------

def create_session(role: str, interview_type: str, difficulty: str,
                   resume_text: str) -> int:
    """Insert a new session and return its id."""
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO sessions (created_at, role, interview_type,
               difficulty, resume_text, status)
               VALUES (?, ?, ?, ?, ?, 'active')""",
            (datetime.utcnow().isoformat(), role, interview_type,
             difficulty, resume_text)
        )
        return cur.lastrowid


def close_session(session_id: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE sessions SET status = 'completed' WHERE id = ?",
            (session_id,)
        )


def get_session(session_id: int) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return dict(row) if row else None


def list_sessions(limit: int = 20) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM sessions ORDER BY created_at DESC LIMIT ?",
            (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Answer helpers
# ---------------------------------------------------------------------------

def save_answer(session_id: int, question_no: int, question: str,
                answer: str, score: dict | None = None) -> int:
    """Persist a single Q&A pair. score is a dict of criterion→value."""
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO answers
               (session_id, question_no, question, answer, score_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (session_id, question_no, question, answer,
             json.dumps(score) if score else None,
             datetime.utcnow().isoformat())
        )
        return cur.lastrowid


def get_answers(session_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM answers WHERE session_id = ? ORDER BY question_no",
            (session_id,)
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["score"] = json.loads(d.pop("score_json")) if d.get("score_json") else None
            result.append(d)
        return result


# ---------------------------------------------------------------------------
# Report helpers
# ---------------------------------------------------------------------------

def save_report(session_id: int, report: dict) -> int:
    """
    Persist the final evaluation report.
    report keys: overall_score, strengths, weaknesses, improvements,
                 study_topics, (any extra keys land in full_report_json)
    """
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO reports
               (session_id, overall_score, strengths, weaknesses,
                improvements, study_topics, full_report_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                session_id,
                report.get("overall_score"),
                json.dumps(report.get("strengths", [])),
                json.dumps(report.get("weaknesses", [])),
                json.dumps(report.get("improvements", [])),
                json.dumps(report.get("study_topics", [])),
                json.dumps(report),
                datetime.utcnow().isoformat(),
            )
        )
        return cur.lastrowid


def get_report(session_id: int) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM reports WHERE session_id = ? ORDER BY id DESC LIMIT 1",
            (session_id,)
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        for field in ("strengths", "weaknesses", "improvements", "study_topics"):
            if d.get(field):
                d[field] = json.loads(d[field])
        if d.get("full_report_json"):
            d["full_report"] = json.loads(d.pop("full_report_json"))
        return d
