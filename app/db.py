"""SQLite database layer for opportunities, applications, and scrape logs."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from app.config import settings


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class _PgCursorWrapper:
    def __init__(self, cur: Any, lastrowid: int = 0) -> None:
        self._cur = cur
        self.lastrowid = lastrowid

    def fetchone(self) -> Any:
        return self._cur.fetchone()

    def fetchall(self) -> list[Any]:
        return self._cur.fetchall()


class _PgConnWrapper:
    def __init__(self, conn: Any) -> None:
        self._conn = conn

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> _PgCursorWrapper:
        pg_sql = sql.replace("?", "%s")
        is_insert = pg_sql.lstrip().upper().startswith("INSERT")
        has_returning = "RETURNING" in pg_sql.upper()
        has_conflict = "ON CONFLICT" in pg_sql.upper()
        if is_insert and not has_returning and not has_conflict:
            pg_sql = f"{pg_sql.rstrip().rstrip(';')} RETURNING id"
            cur = self._conn.execute(pg_sql, params)
            row = cur.fetchone()
            last_id = int(row["id"]) if row and "id" in row else 0
            return _PgCursorWrapper(cur, lastrowid=last_id)
        cur = self._conn.execute(pg_sql, params)
        return _PgCursorWrapper(cur)

    def executescript(self, script: str) -> None:
        for stmt in script.split(";"):
            s = stmt.strip()
            if s:
                self._conn.execute(s)

    def commit(self) -> None:
        self._conn.commit()


class Database:
    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or settings.db_path
        self.use_postgres = db_path is None and bool(settings.database_url)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[Any]:
        if self.use_postgres:
            import psycopg
            from psycopg.rows import dict_row

            conn = psycopg.connect(settings.database_url, row_factory=dict_row, prepare_threshold=None)
            wrapper = _PgConnWrapper(conn)
            try:
                yield wrapper
                conn.commit()
            finally:
                conn.close()
        else:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
                conn.commit()
            finally:
                conn.close()

    def init_schema(self) -> None:
        pk_def = "SERIAL PRIMARY KEY" if self.use_postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
        with self.connect() as conn:
            conn.executescript(
                f"""
                CREATE TABLE IF NOT EXISTS opportunities (
                    id {pk_def},
                    source TEXT NOT NULL,
                    post_type TEXT NOT NULL DEFAULT 'job',
                    title TEXT NOT NULL,
                    company_or_client TEXT NOT NULL DEFAULT 'Unknown',
                    url TEXT NOT NULL UNIQUE,
                    location TEXT NOT NULL DEFAULT 'Not specified',
                    work_mode TEXT NOT NULL DEFAULT 'Not specified',
                    salary_raw TEXT NOT NULL DEFAULT '',
                    salary_label TEXT NOT NULL DEFAULT 'Not disclosed — verify with recruiter',
                    eligibility_status TEXT NOT NULL DEFAULT 'Verify 2026 fresher eligibility',
                    required_skills TEXT NOT NULL DEFAULT '[]',
                    optional_skills TEXT NOT NULL DEFAULT '[]',
                    match_score INTEGER NOT NULL DEFAULT 0,
                    match_reasons TEXT NOT NULL DEFAULT '[]',
                    skill_gaps TEXT NOT NULL DEFAULT '[]',
                    deadline TEXT NOT NULL DEFAULT '',
                    raw_description TEXT NOT NULL DEFAULT '',
                    structured_details TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'new',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS applications (
                    id {pk_def},
                    opportunity_id INTEGER NOT NULL UNIQUE,
                    resume_pdf_path TEXT NOT NULL DEFAULT '',
                    cover_letter TEXT NOT NULL DEFAULT '',
                    tailored_summary TEXT NOT NULL DEFAULT '',
                    user_verified INTEGER NOT NULL DEFAULT 0,
                    applied_at TEXT,
                    notes TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (opportunity_id) REFERENCES opportunities(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS scrape_runs (
                    id {pk_def},
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    sources TEXT NOT NULL DEFAULT '[]',
                    total_found INTEGER NOT NULL DEFAULT 0,
                    new_added INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'running',
                    error TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS chat_messages (
                    id {pk_def},
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    action_json TEXT NOT NULL DEFAULT '{{}}',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pending_actions (
                    id {pk_def},
                    action_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS application_runs (
                    id {pk_def},
                    mode TEXT NOT NULL DEFAULT 'level2',
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    evaluated_count INTEGER NOT NULL DEFAULT 0,
                    submitted_count INTEGER NOT NULL DEFAULT 0,
                    pending_count INTEGER NOT NULL DEFAULT 0,
                    skipped_count INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'running'
                );

                CREATE TABLE IF NOT EXISTS application_attempts (
                    id {pk_def},
                    run_id INTEGER,
                    opportunity_id INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending_review',
                    reason TEXT NOT NULL DEFAULT '',
                    resume_pdf_path TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS application_answers (
                    id {pk_def},
                    opportunity_id INTEGER NOT NULL,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL DEFAULT '',
                    source TEXT NOT NULL DEFAULT 'verified_profile',
                    approved INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS application_evidence (
                    id {pk_def},
                    attempt_id INTEGER,
                    opportunity_id INTEGER NOT NULL,
                    confirmation_text TEXT NOT NULL DEFAULT '',
                    confirmation_url TEXT NOT NULL DEFAULT '',
                    submitted_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS automation_permissions (
                    id {pk_def},
                    automation_level TEXT NOT NULL DEFAULT 'level2',
                    daily_limit INTEGER NOT NULL DEFAULT 0,
                    ask_before_email INTEGER NOT NULL DEFAULT 1,
                    include_freelance INTEGER NOT NULL DEFAULT 1,
                    allowed_sources TEXT NOT NULL DEFAULT '["Company Portals","Naukri","Internshala","LinkedIn","Public Boards"]',
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS followup_tasks (
                    id {pk_def},
                    opportunity_id INTEGER NOT NULL,
                    due_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'scheduled',
                    note TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS interviews (
                    id {pk_def},
                    opportunity_id INTEGER,
                    company TEXT NOT NULL,
                    role TEXT NOT NULL,
                    scheduled_at TEXT NOT NULL DEFAULT '',
                    round_name TEXT NOT NULL DEFAULT 'Technical Round 1',
                    prep_notes TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'scheduled',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS application_events (
                    id {pk_def},
                    opportunity_id INTEGER,
                    event_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    meta_json TEXT NOT NULL DEFAULT '{{}}',
                    created_at TEXT NOT NULL
                );
                """
            )
            if not self.use_postgres:
                cols = [r["name"] for r in conn.execute("PRAGMA table_info(opportunities)").fetchall()]
                if "structured_details" not in cols:
                    conn.execute("ALTER TABLE opportunities ADD COLUMN structured_details TEXT NOT NULL DEFAULT ''")

    def upsert_opportunity(self, data: dict[str, Any]) -> tuple[int, bool]:
        """Insert an opportunity if its URL is new; return (id, is_new)."""
        with self.connect() as conn:
            existing = conn.execute(
                "SELECT id FROM opportunities WHERE url = ?", (data["url"],)
            ).fetchone()
            if existing:
                return int(existing["id"]), False

            cur = conn.execute(
                """
                INSERT INTO opportunities (
                    source, post_type, title, company_or_client, url,
                    location, work_mode, salary_raw, salary_label,
                    eligibility_status, required_skills, optional_skills,
                    match_score, match_reasons, skill_gaps, deadline,
                    raw_description, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["source"],
                    data.get("post_type", "job"),
                    data["title"],
                    data.get("company_or_client", "Unknown"),
                    data["url"],
                    data.get("location", "Not specified"),
                    data.get("work_mode", "Not specified"),
                    data.get("salary_raw", ""),
                    data.get("salary_label", "Not disclosed — verify with recruiter"),
                    data.get("eligibility_status", "Verify 2026 fresher eligibility"),
                    json.dumps(data.get("required_skills", [])),
                    json.dumps(data.get("optional_skills", [])),
                    int(data.get("match_score", 0)),
                    json.dumps(data.get("match_reasons", [])),
                    json.dumps(data.get("skill_gaps", [])),
                    data.get("deadline", ""),
                    data.get("raw_description", ""),
                    data.get("status", "new"),
                    _utc_now(),
                ),
            )
            return int(cur.lastrowid), True

    def list_opportunities(
        self,
        post_type: str | None = None,
        status: str | None = None,
        salary_label: str | None = None,
        min_score: int = 0,
        source: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        query = """
            SELECT o.*, a.resume_pdf_path, a.cover_letter, a.tailored_summary,
                   a.user_verified, a.applied_at, a.notes
            FROM opportunities o
            LEFT JOIN applications a ON o.id = a.opportunity_id
            WHERE o.match_score >= ?
        """
        params: list[Any] = [min_score]
        if post_type:
            query += " AND o.post_type = ?"
            params.append(post_type)
        if status:
            query += " AND o.status = ?"
            params.append(status)
        if salary_label:
            query += " AND o.salary_label = ?"
            params.append(salary_label)
        if source:
            query += " AND o.source = ?"
            params.append(source)

        query += " ORDER BY o.match_score DESC, o.created_at DESC LIMIT ?"
        params.append(limit)

        with self.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._deserialize_row(r) for r in rows]

    def get_opportunity(self, opp_id: int) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT o.*, a.resume_pdf_path, a.cover_letter, a.tailored_summary,
                       a.user_verified, a.applied_at, a.notes
                FROM opportunities o
                LEFT JOIN applications a ON o.id = a.opportunity_id
                WHERE o.id = ?
                """,
                (opp_id,),
            ).fetchone()
        return self._deserialize_row(row) if row else None

    def save_structured_details(self, opp_id: int, details: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE opportunities SET structured_details = ?, raw_description = COALESCE(NULLIF(?, ''), raw_description) WHERE id = ?",
                (json.dumps(details), details.get("raw_text", ""), opp_id),
            )

    def update_status(self, opp_id: int, status: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE opportunities SET status = ? WHERE id = ?", (status, opp_id)
            )

    def save_application_draft(
        self,
        opp_id: int,
        resume_pdf_path: str,
        cover_letter: str,
        tailored_summary: str,
    ) -> None:
        now = _utc_now()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO applications (
                    opportunity_id, resume_pdf_path, cover_letter, tailored_summary,
                    user_verified, updated_at
                ) VALUES (?, ?, ?, ?, 0, ?)
                ON CONFLICT(opportunity_id) DO UPDATE SET
                    resume_pdf_path = excluded.resume_pdf_path,
                    cover_letter = excluded.cover_letter,
                    tailored_summary = excluded.tailored_summary,
                    user_verified = 0,
                    updated_at = excluded.updated_at
                """,
                (opp_id, resume_pdf_path, cover_letter, tailored_summary, now),
            )
            conn.execute(
                "UPDATE opportunities SET status = 'prepared' WHERE id = ?", (opp_id,)
            )

    def verify_application(
        self, opp_id: int, cover_letter: str | None = None, notes: str | None = None
    ) -> None:
        now = _utc_now()
        with self.connect() as conn:
            if cover_letter is not None:
                conn.execute(
                    "UPDATE applications SET cover_letter = ?, user_verified = 1, updated_at = ? WHERE opportunity_id = ?",
                    (cover_letter, now, opp_id),
                )
            else:
                conn.execute(
                    "UPDATE applications SET user_verified = 1, updated_at = ? WHERE opportunity_id = ?",
                    (now, opp_id),
                )
            if notes is not None:
                conn.execute(
                    "UPDATE applications SET notes = ? WHERE opportunity_id = ?",
                    (notes, opp_id),
                )

    def mark_applied(self, opp_id: int, notes: str = "") -> None:
        now = _utc_now()
        with self.connect() as conn:
            conn.execute(
                "UPDATE applications SET applied_at = ?, notes = ?, updated_at = ? WHERE opportunity_id = ?",
                (now, notes, now, opp_id),
            )
            conn.execute(
                "UPDATE opportunities SET status = 'applied' WHERE id = ?", (opp_id,)
            )

    def log_scrape_start(self, sources: list[str]) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO scrape_runs (started_at, sources, status) VALUES (?, ?, 'running')",
                (_utc_now(), json.dumps(sources)),
            )
            return int(cur.lastrowid)

    def log_scrape_finish(
        self, run_id: int, total_found: int, new_added: int, error: str = ""
    ) -> None:
        status = "failed" if error else "completed"
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE scrape_runs
                SET finished_at = ?, total_found = ?, new_added = ?, status = ?, error = ?
                WHERE id = ?
                """,
                (_utc_now(), total_found, new_added, status, error, run_id),
            )

    def list_scrape_runs(self, limit: int = 10) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM scrape_runs ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["sources"] = json.loads(d["sources"])
            result.append(d)
        return result

    @staticmethod
    def _deserialize_row(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        for field in ("required_skills", "optional_skills", "match_reasons", "skill_gaps"):
            try:
                d[field] = json.loads(d.get(field) or "[]")
            except json.JSONDecodeError:
                d[field] = []
        try:
            d["structured_details"] = json.loads(d.get("structured_details") or "{}") if d.get("structured_details") else None
        except json.JSONDecodeError:
            d["structured_details"] = None
        d["user_verified"] = bool(d.get("user_verified", 0))
        return d

    def add_chat_message(self, role: str, content: str, action_data: dict[str, Any] | None = None) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO chat_messages (role, content, action_json, created_at) VALUES (?, ?, ?, ?)",
                (role, content, json.dumps(action_data or {}), _utc_now()),
            )
            return int(cur.lastrowid)

    def get_chat_history(self, limit: int = 50) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM chat_messages ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        out = []
        for r in reversed(rows):
            d = dict(r)
            try:
                d["action"] = json.loads(d.pop("action_json", "{}") or "{}")
            except json.JSONDecodeError:
                d["action"] = {}
            out.append(d)
        return out

    def clear_chat_history(self) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM chat_messages")

    def create_pending_action(self, action_type: str, payload: dict[str, Any]) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO pending_actions (action_type, payload_json, status, created_at) VALUES (?, ?, 'pending', ?)",
                (action_type, json.dumps(payload), _utc_now()),
            )
            return int(cur.lastrowid)

    def get_pending_action(self, action_id: int) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM pending_actions WHERE id = ?", (action_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["payload"] = json.loads(d.pop("payload_json", "{}") or "{}")
        return d

    def resolve_pending_action(self, action_id: int, status: str) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE pending_actions SET status = ? WHERE id = ?", (status, action_id))

    def get_automation_permissions(self) -> dict[str, Any]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM automation_permissions ORDER BY id ASC LIMIT 1").fetchone()
            if not row:
                default_sources = json.dumps(["Company Portals", "Naukri", "Internshala", "LinkedIn", "Public Boards"])
                conn.execute(
                    """
                    INSERT INTO automation_permissions (
                        automation_level, daily_limit, ask_before_email, include_freelance, allowed_sources, updated_at
                    ) VALUES ('level2', 0, 1, 1, ?, ?)
                    """,
                    (default_sources, _utc_now()),
                )
                row = conn.execute("SELECT * FROM automation_permissions ORDER BY id ASC LIMIT 1").fetchone()
        d = dict(row)
        d["ask_before_email"] = bool(d.get("ask_before_email", 1))
        d["include_freelance"] = bool(d.get("include_freelance", 1))
        try:
            d["allowed_sources"] = json.loads(d.get("allowed_sources") or "[]")
        except json.JSONDecodeError:
            d["allowed_sources"] = []
        return d

    def update_automation_permissions(self, data: dict[str, Any]) -> dict[str, Any]:
        current = self.get_automation_permissions()
        level = data.get("automation_level", current["automation_level"])
        daily_limit = int(data.get("daily_limit", current["daily_limit"]))
        ask_email = 1 if data.get("ask_before_email", current["ask_before_email"]) else 0
        inc_freelance = 1 if data.get("include_freelance", current["include_freelance"]) else 0
        sources = json.dumps(data.get("allowed_sources", current["allowed_sources"]))
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE automation_permissions
                SET automation_level = ?, daily_limit = ?, ask_before_email = ?, include_freelance = ?, allowed_sources = ?, updated_at = ?
                WHERE id = ?
                """,
                (level, daily_limit, ask_email, inc_freelance, sources, _utc_now(), current["id"]),
            )
        return self.get_automation_permissions()

    def log_application_event(self, event_type: str, message: str, opp_id: int | None = None, meta: dict[str, Any] | None = None) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO application_events (opportunity_id, event_type, message, meta_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (opp_id, event_type, message, json.dumps(meta or {}), _utc_now()),
            )

    def list_application_events(self, limit: int = 60) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM application_events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["meta"] = json.loads(d.pop("meta_json", "{}") or "{}")
            except json.JSONDecodeError:
                d["meta"] = {}
            out.append(d)
        return out

    def start_application_run(self, mode: str = "level2") -> int:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO application_runs (mode, started_at, status) VALUES (?, ?, 'running')",
                (mode, _utc_now()),
            )
            return int(cur.lastrowid)

    def finish_application_run(self, run_id: int, evaluated: int, submitted: int, pending: int, skipped: int) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE application_runs
                SET finished_at = ?, evaluated_count = ?, submitted_count = ?, pending_count = ?, skipped_count = ?, status = 'completed'
                WHERE id = ?
                """,
                (_utc_now(), evaluated, submitted, pending, skipped, run_id),
            )

    def create_application_attempt(self, run_id: int | None, opp_id: int, status: str, reason: str, pdf_path: str = "") -> int:
        now = _utc_now()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO application_attempts (run_id, opportunity_id, status, reason, resume_pdf_path, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (run_id, opp_id, status, reason, pdf_path, now, now),
            )
            return int(cur.lastrowid)

    def list_pending_attempts(self, limit: int = 50) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT att.*, o.title, o.company_or_client, o.source, o.url, o.location, o.match_score, o.salary_label
                FROM application_attempts att
                JOIN opportunities o ON o.id = att.opportunity_id
                WHERE att.status = 'pending_review'
                ORDER BY att.id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def resolve_application_attempt(self, attempt_id: int, status: str, reason: str = "") -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM application_attempts WHERE id = ?", (attempt_id,)).fetchone()
            if not row:
                return None
            conn.execute(
                "UPDATE application_attempts SET status = ?, reason = ?, updated_at = ? WHERE id = ?",
                (status, reason or row["reason"], _utc_now(), attempt_id),
            )
        return dict(row)

    def record_application_evidence(self, attempt_id: int | None, opp_id: int, confirmation_text: str, confirmation_url: str = "") -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO application_evidence (attempt_id, opportunity_id, confirmation_text, confirmation_url, submitted_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (attempt_id, opp_id, confirmation_text, confirmation_url, _utc_now()),
            )
            return int(cur.lastrowid)

    def list_application_history(self, limit: int = 50) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT o.id AS opportunity_id, o.company_or_client, o.title, o.source, o.url, o.status,
                       a.resume_pdf_path, a.applied_at, e.confirmation_text, e.confirmation_url, e.submitted_at
                FROM opportunities o
                LEFT JOIN applications a ON o.id = a.opportunity_id
                LEFT JOIN application_evidence e ON o.id = e.opportunity_id
                WHERE o.status = 'applied'
                ORDER BY COALESCE(e.submitted_at, a.applied_at, o.created_at) DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def save_application_answer(self, opp_id: int, question: str, answer: str, approved: bool = False) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO application_answers (opportunity_id, question, answer, source, approved, created_at) VALUES (?, ?, ?, 'verified_profile', ?, ?)",
                (opp_id, question, answer, 1 if approved else 0, _utc_now()),
            )
            return int(cur.lastrowid)

    def list_interviews(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM interviews ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

    def create_interview(self, company: str, role: str, scheduled_at: str = "", round_name: str = "Technical Round 1", prep_notes: str = "", opp_id: int | None = None) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO interviews (opportunity_id, company, role, scheduled_at, round_name, prep_notes, status, created_at) VALUES (?, ?, ?, ?, ?, ?, 'scheduled', ?)",
                (opp_id, company, role, scheduled_at, round_name, prep_notes, _utc_now()),
            )
            return int(cur.lastrowid)
