"""Recruiter follow-up scheduler & polite draft generator (respects ask_before_email)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from app.db import Database, _utc_now
from app.profile_facts import CANDIDATE_FACTS


def schedule_followup(db: Database, opp_id: int, days_ahead: int = 5, note: str = "") -> int:
    due = (datetime.now(timezone.utc) + timedelta(days=days_ahead)).isoformat()
    with db.connect() as conn:
        cur = conn.execute(
            "INSERT INTO followup_tasks (opportunity_id, due_at, status, note, created_at) VALUES (?, ?, 'scheduled', ?, ?)",
            (opp_id, due, note or f"Follow up {days_ahead} days after application", _utc_now()),
        )
        fid = int(cur.lastrowid)
    db.log_application_event("followup_scheduled", f"Scheduled follow-up #{fid} for opportunity #{opp_id} in {days_ahead} days.", opp_id=opp_id)
    return fid


def list_followups(db: Database, limit: int = 50) -> list[dict[str, Any]]:
    with db.connect() as conn:
        rows = conn.execute(
            """
            SELECT f.*, o.company_or_client, o.title, o.url
            FROM followup_tasks f
            JOIN opportunities o ON o.id = f.opportunity_id
            ORDER BY f.due_at ASC LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def draft_followup_message(opp: dict[str, Any]) -> dict[str, str]:
    company = opp.get("company_or_client") or "Hiring Team"
    title = opp.get("title") or "Software Developer"
    subject = f"Follow-up: {title} Application — {CANDIDATE_FACTS['name']}"
    body = (
        f"Dear {company} Hiring Team,\n\n"
        f"I hope you are doing well. I recently applied for the {title} role and wanted to briefly reiterate "
        f"my strong interest. As a 2026 B.Tech CSE graduate and recent AI Automation Intern at ROPODS, "
        f"I bring hands-on experience in Python, React, SQL, and AI-integrated full-stack applications.\n\n"
        f"Portfolio: {CANDIDATE_FACTS['portfolio']} | GitHub: {CANDIDATE_FACTS['github']}\n\n"
        f"Thank you for your time and consideration.\n\n"
        f"Best regards,\n{CANDIDATE_FACTS['name']}\n{CANDIDATE_FACTS['phone']}"
    )
    return {"subject": subject, "body": body}
