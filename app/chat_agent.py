"""In-portal AI Agent with tool routing and confirmation gates for external actions."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.db import Database
from app.llm_client import llm_client
from app.matcher import score_opportunity
from app.notifier import send_recruiter_application_email
from app.profile_facts import get_active_profile
from app.resume_builder import generate_tailored_pdf


def _extract_jd_fields(raw_text: str) -> dict[str, str]:
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    title = "Software Developer"
    company = "Target Company"
    location = "Hyderabad, Telangana"
    salary = ""
    deadline = ""
    for ln in lines[:12]:
        low = ln.lower()
        if low.startswith("company:") or low.startswith("posted by:"):
            company = ln.split(":", 1)[1].strip()
        elif low.startswith("role") or low.startswith("position:") or low.startswith("job title:"):
            title = ln.split(":", 1)[-1].strip(" -–:")
        elif low.startswith("location:") or "hyderabad" in low or "bengaluru" in low or "chennai" in low:
            if len(ln) < 60:
                location = ln.replace("Location:", "").strip()
        elif "ctc" in low or "lpa" in low or "stipend" in low:
            salary = ln[:80]
        elif "apply by" in low or "apply before" in low or "deadline" in low:
            deadline = ln.split(":", 1)[-1].strip()[:60]
    if company == "Target Company" and lines:
        if "|" in lines[0]:
            company = lines[0].split("|")[0].strip()[:40]
            if len(lines) > 1 and len(lines[1]) < 60:
                title = lines[1]
    return {
        "title": title[:80],
        "company": company[:60],
        "location": location[:60],
        "salary_raw": salary,
        "deadline": deadline,
    }


async def handle_chat_message(db: Database, user_message: str, user_id: int = 1) -> dict[str, Any]:
    """Route a natural-language user instruction to the appropriate backend tool."""
    profile = get_active_profile(db, user_id)
    candidate_name = (profile.get("name") or "the user").title()
    db.add_chat_message("user", user_message, user_id=user_id)
    recent_opps = db.list_opportunities(limit=25, user_id=user_id)
    opp_summary = "\n".join(
        f"- id={o['id']} | {o['company_or_client']} | {o['title']} | loc={o['location']} | score={o['match_score']} | status={o['status']}"
        for o in recent_opps[:15]
    )

    router_prompt = f"""You are {candidate_name}'s in-portal Job Search AI Agent.
Decide which ONE tool to call based on the user's message.

Available tools:
1. "add_job_and_prepare_resume": User pasted a Job Description (JD) or asked to create/prepare a resume for a new job/company not yet in the list.
   args: {{"title": "...", "company": "...", "location": "...", "salary_raw": "...", "deadline": "...", "raw_description": "..."}}
2. "regenerate_resume": User wants to generate or regenerate the resume PDF for an existing opportunity in the DB.
   args: {{"opp_id": <int>}}
3. "search_opportunities": User wants to find, list, or filter jobs in the portal (e.g., "show Hyderabad jobs", "top matches", "applied jobs").
   args: {{"query": "...", "status": "all|new|prepared|applied|skipped", "min_score": <int>}}
4. "trigger_portal_scan": User wants to scan/scrape job portals now for new openings.
   args: {{}}
5. "prepare_recruiter_email": User wants to email a recruiter or HR for an opportunity (ALWAYS requires user confirmation before sending).
   args: {{"opp_id": <int>, "to_email": "..."}}
6. "mark_status": User wants to mark an opportunity as "applied" (requires confirmation) or "skipped".
   args: {{"opp_id": <int>, "status": "applied|skipped"}}
7. "run_auto_apply": User asks to run the Level 2 auto-apply / eligibility pipeline or queue pending reviews.
   args: {{"limit": 10}}
8. "answer_question": General question about {candidate_name}'s profile, skills, resume rules, or summary of current opportunities.
   args: {{"reply": "..."}}

Current top opportunities in DB:
{opp_summary}

User message:
{user_message[:3500]}

Return ONLY valid JSON:
{{"tool": "<tool_name>", "args": {{...}}}}"""

    plan = await llm_client.complete_json(router_prompt, tier="fast")
    if not plan or not plan.get("tool"):
        # Deterministic fallback if LLM is temporarily unavailable
        if len(user_message) > 220 and any(k in user_message.lower() for k in ("responsibilities", "requirements", "skills", "ctc", "location", "experience")):
            plan = {"tool": "add_job_and_prepare_resume", "args": _extract_jd_fields(user_message) | {"raw_description": user_message}}
        elif any(k in user_message.lower() for k in ("scan", "scrape", "fetch new")):
            plan = {"tool": "trigger_portal_scan", "args": {}}
        else:
            plan = {"tool": "search_opportunities", "args": {"query": user_message[:60], "status": "all", "min_score": 0}}

    tool = plan.get("tool", "answer_question")
    args = plan.get("args") or {}
    action_data: dict[str, Any] = {"tool": tool}
    reply = ""

    if tool == "add_job_and_prepare_resume":
        raw_desc = args.get("raw_description") or user_message
        fallback_fields = _extract_jd_fields(raw_desc)
        title = (args.get("title") or fallback_fields["title"]).strip()
        company = (args.get("company") or fallback_fields["company"]).strip()
        location = (args.get("location") or fallback_fields["location"]).strip()
        salary_raw = (args.get("salary_raw") or fallback_fields["salary_raw"]).strip()
        deadline = (args.get("deadline") or fallback_fields["deadline"]).strip()

        slug_url = f"https://portal.local/jd/{re.sub(r'[^a-z0-9]+', '-', f'{company}-{title}'.lower()).strip('-')}"
        eval_res = await score_opportunity(
            {
                "title": title,
                "company_or_client": company,
                "location": location,
                "salary_raw": salary_raw,
                "raw_description": raw_desc,
                "post_type": "job",
            },
            profile=profile,
        )
        opp_id, _ = db.upsert_opportunity(
            {
                "source": "Portal Chat",
                "post_type": "job",
                "title": title,
                "company_or_client": company,
                "url": slug_url,
                "location": location,
                "work_mode": "On-site" if "on-site" in raw_desc.lower() or "onsite" in raw_desc.lower() else "Not specified",
                "salary_raw": salary_raw,
                "salary_label": eval_res.get("salary_label", "Verify with recruiter"),
                "eligibility_status": eval_res.get("eligibility_status", "Eligible"),
                "required_skills": eval_res.get("required_skills", []),
                "optional_skills": eval_res.get("optional_skills", []),
                "match_score": eval_res.get("match_score", 75),
                "match_reasons": eval_res.get("match_reasons", []),
                "skill_gaps": eval_res.get("skill_gaps", []),
                "deadline": deadline,
                "raw_description": raw_desc,
                "status": "prepared",
            },
            user_id=user_id,
        )
        opp = db.get_opportunity(opp_id, user_id=user_id)
        pdf_res = await generate_tailored_pdf(opp, profile=profile)
        db.save_application_draft(opp_id, pdf_res["pdf_path"], pdf_res["cover_letter"], pdf_res["tailored_summary"], user_id=user_id)
        action_data.update({
            "opp_id": opp_id,
            "pdf_url": f"/api/resumes/{pdf_res['pdf_filename']}",
            "pdf_filename": pdf_res["pdf_filename"],
            "refresh_opportunities": True,
        })
        reply = (
            f"Prepared tailored 1-page ATS resume for **{company} — {title}** "
            f"(Match: {opp['match_score']}%).\n\n"
            f"PDF: `{pdf_res['pdf_filename']}` is ready to preview/download."
        )

    elif tool == "regenerate_resume":
        opp_id = int(args.get("opp_id") or 0)
        opp = db.get_opportunity(opp_id, user_id=user_id) if opp_id else None
        if not opp:
            reply = "I couldn't find that opportunity ID. Try asking me to list matching jobs first."
        else:
            pdf_res = await generate_tailored_pdf(opp, profile=profile)
            db.save_application_draft(opp_id, pdf_res["pdf_path"], pdf_res["cover_letter"], pdf_res["tailored_summary"], user_id=user_id)
            action_data.update({
                "opp_id": opp_id,
                "pdf_url": f"/api/resumes/{pdf_res['pdf_filename']}",
                "pdf_filename": pdf_res["pdf_filename"],
                "refresh_opportunities": True,
            })
            reply = f"Regenerated tailored PDF `{pdf_res['pdf_filename']}` for **{opp['company_or_client']} — {opp['title']}**."

    elif tool == "search_opportunities":
        q = str(args.get("query") or "").lower().strip()
        status = args.get("status")
        if status == "all":
            status = None
        min_score = int(args.get("min_score") or 0)
        items = db.list_opportunities(status=status, min_score=min_score, limit=50, user_id=user_id)
        if q:
            tokens = [t for t in re.split(r"\s+", q) if len(t) > 2 and t not in ("show", "find", "jobs", "with", "for", "the", "all")]
            if tokens:
                filtered = [
                    o for o in items
                    if any(t in f"{o['title']} {o['company_or_client']} {o['location']} {o['raw_description']}".lower() for t in tokens)
                ]
                if filtered:
                    items = filtered
        top = items[:6]
        if not top:
            reply = "No matching opportunities found for those filters."
        else:
            lines = [
                f"- **#{o['id']} {o['company_or_client']}** — {o['title']} ({o['location']}, {o['match_score']}%, `{o['status']}`)"
                for o in top
            ]
            reply = f"Found {len(items)} matching opportunities (showing top {len(top)}):\n" + "\n".join(lines)
        action_data["matches"] = [{"id": o["id"], "title": o["title"], "company": o["company_or_client"]} for o in top]

    elif tool == "trigger_portal_scan":
        from app.main import run_discovery_pipeline
        res = await run_discovery_pipeline(include_public=True, user_id=user_id)
        action_data["refresh_opportunities"] = True
        reply = f"Portal scan complete: found **{res.get('total_found', 0)}** posts, added **{res.get('new_added', 0)}** new opportunities."

    elif tool == "prepare_recruiter_email":
        opp_id = int(args.get("opp_id") or 0)
        to_email = str(args.get("to_email") or "").strip()
        opp = db.get_opportunity(opp_id, user_id=user_id) if opp_id else None
        if not opp or not to_email:
            reply = "Please specify both the opportunity (company/ID) and the recruiter's email address."
        else:
            if not opp.get("resume_pdf_path"):
                pdf_res = await generate_tailored_pdf(opp, profile=profile)
                db.save_application_draft(opp_id, pdf_res["pdf_path"], pdf_res["cover_letter"], pdf_res["tailored_summary"], user_id=user_id)
                opp = db.get_opportunity(opp_id, user_id=user_id)
            action_id = db.create_pending_action(
                "send_recruiter_email",
                {
                    "opp_id": opp_id,
                    "to_email": to_email,
                    "company": opp["company_or_client"],
                    "title": opp["title"],
                    "pdf_path": opp.get("resume_pdf_path", ""),
                },
                user_id=user_id,
            )
            action_data.update({
                "pending_action_id": action_id,
                "confirmation_required": True,
                "confirm_label": f"Send Email + PDF to {to_email}",
            })
            reply = (
                f"Ready to email **{to_email}** for **{opp['company_or_client']} — {opp['title']}** "
                f"with your tailored PDF attached. Click **Confirm** below to send."
            )

    elif tool == "mark_status":
        opp_id = int(args.get("opp_id") or 0)
        new_status = str(args.get("status") or "").lower()
        opp = db.get_opportunity(opp_id, user_id=user_id) if opp_id else None
        if not opp:
            reply = "Could not find that opportunity in the database."
        elif new_status == "skipped":
            db.update_status(opp_id, "skipped", user_id=user_id)
            action_data["refresh_opportunities"] = True
            reply = f"Skipped **#{opp_id} {opp['company_or_client']} — {opp['title']}**."
        elif new_status == "applied":
            action_id = db.create_pending_action(
                "mark_applied",
                {"opp_id": opp_id, "company": opp["company_or_client"], "title": opp["title"]},
                user_id=user_id,
            )
            action_data.update({
                "pending_action_id": action_id,
                "confirmation_required": True,
                "confirm_label": f"Confirm Mark Applied ({opp['company_or_client']})",
            })
            reply = f"Please confirm marking **#{opp_id} {opp['company_or_client']} — {opp['title']}** as **Applied**."
        else:
            reply = "Specify whether to mark it as `applied` or `skipped`."

    elif tool == "run_auto_apply":
        from app.application_orchestrator import run_application_pipeline
        res = await run_application_pipeline(db, limit=int(args.get("limit") or 10), user_id=user_id)
        action_data["refresh_opportunities"] = True
        reply = (
            f"Automation Run #{res['run_id']} ({res['mode']}) complete:\n"
            f"- Evaluated: **{res['evaluated']}**\n"
            f"- Queued in Pending Review: **{res['pending_review']}**\n"
            f"- Skipped (duplicate/ineligible): **{res['skipped']}**"
        )

    else:
        reply = str(args.get("reply") or (
            f"I can scan portals, filter matches, parse pasted JDs into tailored 1-page ATS PDFs, "
            f"and prepare recruiter emails (with your confirmation). Currently tracking {len(recent_opps)} opportunities."
        ))

    db.add_chat_message("assistant", reply, action_data, user_id=user_id)
    return {"reply": reply, "action": action_data}


def confirm_pending_action(db: Database, action_id: int, approve: bool, user_id: int = 1) -> dict[str, Any]:
    pending = db.get_pending_action(action_id, user_id=user_id)
    if not pending:
        return {"ok": False, "message": "Action not found."}
    if pending["status"] != "pending":
        return {"ok": False, "message": f"Action already {pending['status']}."}

    if not approve:
        db.resolve_pending_action(action_id, "cancelled", user_id=user_id)
        msg = "Cancelled external action."
        db.add_chat_message("assistant", msg, {"cancelled_action_id": action_id}, user_id=user_id)
        return {"ok": True, "status": "cancelled", "message": msg}

    profile = get_active_profile(db, user_id)
    candidate_name = (profile.get("name") or "Candidate").title()
    payload = pending["payload"]
    atype = pending["action_type"]
    if atype == "send_recruiter_email":
        opp = db.get_opportunity(int(payload["opp_id"]), user_id=user_id)
        if not opp:
            return {"ok": False, "message": "Opportunity not found."}
        pdf_path = payload.get("pdf_path") or opp.get("resume_pdf_path") or ""
        try:
            res = send_recruiter_application_email(
                to_email=payload["to_email"],
                subject=f"Application for {opp['title']} — {candidate_name}",
                body_text=opp.get("cover_letter") or "Please find attached my tailored resume.",
                pdf_path=pdf_path,
            )
            db.verify_application(int(payload["opp_id"]), notes=f"Emailed {payload['to_email']}", user_id=user_id)
            db.mark_applied(int(payload["opp_id"]), notes=f"Emailed {payload['to_email']}", user_id=user_id)
            db.resolve_pending_action(action_id, "executed", user_id=user_id)
            msg = f"Email sent to {res.get('sent_to', payload['to_email'])} with {res.get('attachment', 'PDF')}."
            db.add_chat_message("assistant", msg, {"executed_action_id": action_id, "refresh_opportunities": True}, user_id=user_id)
            return {"ok": True, "status": "executed", "message": msg, "refresh_opportunities": True}
        except Exception as exc:
            db.resolve_pending_action(action_id, "failed", user_id=user_id)
            msg = f"Email failed: {exc}"
            db.add_chat_message("assistant", msg, {"executed_action_id": action_id}, user_id=user_id)
            return {"ok": False, "status": "failed", "message": msg}

    if atype == "mark_applied":
        db.mark_applied(int(payload["opp_id"]), notes="Confirmed via portal AI agent", user_id=user_id)
        db.resolve_pending_action(action_id, "executed", user_id=user_id)
        msg = f"Marked **{payload['company']} — {payload['title']}** as Applied."
        db.add_chat_message("assistant", msg, {"executed_action_id": action_id, "refresh_opportunities": True}, user_id=user_id)
        return {"ok": True, "status": "executed", "message": msg, "refresh_opportunities": True}

    return {"ok": False, "message": "Unknown action type."}
