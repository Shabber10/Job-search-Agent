"""Duplicate detector preventing double applications to the same role or URL."""

from __future__ import annotations

import re
from typing import Any

from app.db import Database


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _norm_url(url: str) -> str:
    u = (url or "").strip().lower().split("?")[0].rstrip("/")
    return u


def is_duplicate_application(db: Database, opp: dict[str, Any]) -> tuple[bool, str]:
    """Return (True, reason) if already applied or already queued in pending_review."""
    target_url = _norm_url(opp.get("url", ""))
    target_key = (_norm(opp.get("company_or_client", "")), _norm(opp.get("title", "")))

    existing = db.list_opportunities(limit=300)
    for row in existing:
        if row["id"] == opp.get("id"):
            continue
        if row.get("status") == "applied":
            if target_url and _norm_url(row.get("url", "")) == target_url:
                return True, f"Already applied to this URL (opportunity #{row['id']})."
            if target_key[0] and target_key[1]:
                if (_norm(row.get("company_or_client", "")), _norm(row.get("title", ""))) == target_key:
                    return True, f"Already applied to {row['company_or_client']} — {row['title']} (#{row['id']})."

    for att in db.list_pending_attempts(limit=200):
        if att.get("opportunity_id") == opp.get("id"):
            return True, f"Already in Pending Review (attempt #{att['id']})."

    return False, ""
