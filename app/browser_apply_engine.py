"""Permitted browser-based application pre-fill engine (never bypasses CAPTCHAs)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.application_form_parser import parse_application_form
from app.db import Database


async def prepare_browser_application(db: Database, opp: dict[str, Any]) -> dict[str, Any]:
    """Inspect form, save mapped answers, and escalate if CAPTCHA, login wall, or unknown questions exist."""
    url = opp.get("url") or ""
    parsed = await parse_application_form(url, opp)

    for f in parsed.get("fields", []):
        if f.get("label") and f.get("answer") and not f.get("needs_user_input") and f.get("type") != "file":
            db.save_application_answer(opp["id"], f["label"], f["answer"], approved=True)
        elif f.get("needs_user_input"):
            db.save_application_answer(opp["id"], f["label"], "", approved=False)

    if not parsed.get("ok") or parsed.get("blocked_reason"):
        reason = parsed.get("blocked_reason") or "Unsupported form flow — escalated to Pending Review."
        att_id = db.create_application_attempt(
            run_id=None,
            opp_id=opp["id"],
            status="pending_review",
            reason=reason,
            pdf_path=opp.get("resume_pdf_path") or "",
        )
        db.log_application_event("form_escalated", f"Form check for #{opp['id']}: {reason}", opp_id=opp["id"])
        return {
            "ready_to_submit": False,
            "attempt_id": att_id,
            "reason": reason,
            "fields_count": len(parsed.get("fields", [])),
            "unknown_questions": parsed.get("unknown_questions", []),
        }

    pdf_exists = bool(opp.get("resume_pdf_path") and Path(opp["resume_pdf_path"]).exists())
    db.log_application_event(
        "form_parsed",
        f"Parsed {len(parsed.get('fields', []))} fields for #{opp['id']} (pdf_ready={pdf_exists}).",
        opp_id=opp["id"],
    )
    return {
        "ready_to_submit": len(parsed.get("fields", [])) > 0 and pdf_exists,
        "fields_count": len(parsed.get("fields", [])),
        "unknown_questions": [],
        "reason": "All detected fields mapped from verified profile." if parsed.get("fields") else "No standard HTML form fields detected; use guided apply.",
    }
