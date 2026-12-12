"""Application submission verifier enforcing evidence before marking Applied."""

from __future__ import annotations

from typing import Any

from app.db import Database


def verify_and_mark_applied(
    db: Database,
    opp_id: int,
    confirmation_text: str,
    confirmation_url: str = "",
    attempt_id: int | None = None,
) -> dict[str, Any]:
    """Record submission evidence and mark opportunity as applied only when evidence is non-empty."""
    clean_text = (confirmation_text or "").strip()
    if not clean_text and not (confirmation_url or "").strip():
        raise ValueError("Cannot mark as applied without submission confirmation text or URL.")

    ev_id = db.record_application_evidence(
        attempt_id=attempt_id,
        opp_id=opp_id,
        confirmation_text=clean_text or f"Confirmed via {confirmation_url}",
        confirmation_url=confirmation_url,
    )
    if attempt_id:
        db.resolve_application_attempt(attempt_id, "submitted", clean_text)
    db.mark_applied(opp_id, notes=clean_text)
    db.log_application_event(
        "application_submitted",
        f"Verified submission recorded for opportunity #{opp_id}: {clean_text}",
        opp_id=opp_id,
        meta={"evidence_id": ev_id, "confirmation_url": confirmation_url},
    )
    return {"ok": True, "evidence_id": ev_id, "opportunity_id": opp_id}
