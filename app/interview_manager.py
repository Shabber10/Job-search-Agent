"""Interview intelligence & role-specific preparation generator."""

from __future__ import annotations

from typing import Any

from app.db import Database
from app.llm_client import llm_client
from app.profile_facts import get_active_profile


async def generate_interview_prep(db: Database, interview_id: int, user_id: int = 1) -> dict[str, Any]:
    """Generate role-specific interview preparation notes grounded in the user's verified projects."""
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM interviews WHERE id = ? AND user_id = ?", (interview_id, user_id)).fetchone()
    if not row:
        return {"ok": False, "prep_notes": "Interview not found."}

    profile = get_active_profile(db, user_id)
    iv = dict(row)
    opp = db.get_opportunity(iv["opportunity_id"], user_id=user_id) if iv.get("opportunity_id") else None
    jd = (opp.get("raw_description") or "")[:1800] if opp else ""

    intern = profile.get("internship") or {}
    proj_lines = [
        f"- {p.get('name', 'Project')}: {p.get('stack', '')}"
        for p in (profile.get("projects") or [])[:4]
    ]
    if intern.get("company"):
        proj_lines.insert(0, f"- {intern.get('company')} ({intern.get('role', 'Intern')}): {', '.join(intern.get('tools') or [])}")

    candidate_name = (profile.get("name") or "Candidate").title()
    prompt = f"""Generate concise, actionable interview preparation notes for {candidate_name}.
Company: {iv['company']}
Role: {iv['role']}
Round: {iv['round_name']}
JD Excerpt: {jd}

Candidate's Verified Projects & Internship to reference:
{chr(10).join(proj_lines) or '- Core programming & problem-solving projects'}

Return JSON:
{{"prep_bullets": ["5-7 specific technical & project-defense questions + key talking points"]}}"""

    res = await llm_client.complete_json(prompt, tier="fast")
    bullets = (res.get("prep_bullets") if isinstance(res, dict) else (res if isinstance(res, list) else None)) or [
        f"Review {iv['role']} core fundamentals, SQL joins & indexing, and REST API status codes.",
        *[f"Be ready to walk through architecture and trade-offs of {p.get('name', 'your project')}." for p in (profile.get("projects") or [])[:2]],
        f"Prepare 2 smart questions to ask {iv['company']} about team engineering workflow and onboarding.",
    ]
    prep_text = "\n".join(f"• {b}" for b in bullets)

    with db.connect() as conn:
        conn.execute("UPDATE interviews SET prep_notes = ? WHERE id = ? AND user_id = ?", (prep_text, interview_id, user_id))
    db.log_application_event("interview_prep_generated", f"Generated prep notes for {iv['company']} ({iv['role']}).", opp_id=iv.get("opportunity_id"), user_id=user_id)
    return {"ok": True, "interview_id": interview_id, "prep_notes": prep_text}
