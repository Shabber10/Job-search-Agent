"""Application orchestrator coordinating Eligibility, Duplicates, PDF Prep, and Level 1/2/3 workflow."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.application_eligibility import assess_application_readiness
from app.db import Database
from app.duplicate_detector import is_duplicate_application
from app.resume_builder import generate_tailored_pdf


async def run_application_pipeline(db: Database, limit: int = 10) -> dict[str, Any]:
    """Evaluate top eligible opportunities, prepare PDFs, and queue/escalate per automation_level."""
    perms = db.get_automation_permissions()
    level = perms.get("automation_level", "level2")
    daily_limit = int(perms.get("daily_limit") or 0)
    run_id = db.start_application_run(mode=level)
    db.log_application_event("run_started", f"Started {level} automation run (daily_limit={daily_limit or 'unlimited'}).")

    candidates = [
        o for o in db.list_opportunities(min_score=50, limit=100)
        if o.get("status") in ("new", "prepared")
    ][:limit]

    evaluated = 0
    submitted = 0
    pending = 0
    skipped = 0

    for opp in candidates:
        if daily_limit > 0 and (submitted + pending) >= daily_limit:
            break
        evaluated += 1

        is_dup, dup_reason = is_duplicate_application(db, opp)
        if is_dup:
            skipped += 1
            db.log_application_event("duplicate_skipped", dup_reason, opp_id=opp["id"])
            continue

        readiness = assess_application_readiness(opp, perms)
        if not readiness["eligible"]:
            skipped += 1
            db.log_application_event("ineligible_skipped", "; ".join(readiness["reasons"]), opp_id=opp["id"])
            continue

        # Ensure tailored 1-page ATS resume PDF exists
        pdf_path = opp.get("resume_pdf_path") or ""
        if not pdf_path or not Path(pdf_path).exists():
            res = await generate_tailored_pdf(opp)
            pdf_path = res["pdf_path"]
            db.save_application_draft(
                opp_id=opp["id"],
                resume_pdf_path=pdf_path,
                cover_letter=res["cover_letter"],
                tailored_summary=res["tailored_summary"],
            )

        if level == "level1" or readiness["escalate"]:
            reason = "; ".join(readiness["escalations"]) if readiness["escalations"] else "Level 1 Assisted: awaiting user confirmation."
            db.create_application_attempt(run_id, opp["id"], "pending_review", reason, pdf_path=pdf_path)
            pending += 1
            db.log_application_event("pending_review", f"Queued #{opp['id']} ({opp['company_or_client']}): {reason}", opp_id=opp["id"])
        else:
            # Level 2/3 supported internal prep ready — still require verified submission evidence before marking Applied
            reason = "Prepared & verified ready for supported submission; awaiting submission confirmation."
            db.create_application_attempt(run_id, opp["id"], "pending_review", reason, pdf_path=pdf_path)
            pending += 1
            db.log_application_event("ready_for_submit", f"Ready #{opp['id']} ({opp['company_or_client']})", opp_id=opp["id"])

    db.finish_application_run(run_id, evaluated, submitted, pending, skipped)
    db.log_application_event(
        "run_finished",
        f"Run #{run_id} complete: evaluated={evaluated}, pending_review={pending}, skipped={skipped}.",
    )
    return {
        "run_id": run_id,
        "mode": level,
        "evaluated": evaluated,
        "submitted": submitted,
        "pending_review": pending,
        "skipped": skipped,
    }
