"""Interview intelligence & role-specific preparation generator."""

from __future__ import annotations

from typing import Any

from app.db import Database
from app.llm_client import llm_client


async def generate_interview_prep(db: Database, interview_id: int) -> dict[str, Any]:
    """Generate role-specific interview preparation notes grounded in Shabber's verified projects."""
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM interviews WHERE id = ?", (interview_id,)).fetchone()
    if not row:
        return {"ok": False, "prep_notes": "Interview not found."}

    iv = dict(row)
    opp = db.get_opportunity(iv["opportunity_id"]) if iv.get("opportunity_id") else None
    jd = (opp.get("raw_description") or "")[:1800] if opp else ""

    prompt = f"""Generate concise, actionable interview preparation notes for Shabber Hussain.
Company: {iv['company']}
Role: {iv['role']}
Round: {iv['round_name']}
JD Excerpt: {jd}

Shabber's Verified Projects & Internship to reference:
- ROPODS Internship: Python, Pytest, Appium Android automation, ~90% manual test-prep time saved.
- KisanDirect: Flask 3, SQLAlchemy, JWT auth, React 18, Razorpay checkout, hexagon geolocation.
- StockSense India: NSE stock analytics, Gemini AI BUY/SELL/HOLD, exponential retries & fallback caching.
- VoiceWeaver v2: Node.js/Express, Tesseract.js OCR, Edge Neural TTS, SSML, Web Audio API.

Return JSON:
{{"prep_bullets": ["5-7 specific technical & project-defense questions + key talking points"]}}"""

    res = await llm_client.complete_json(prompt, tier="fast")
    bullets = (res or {}).get("prep_bullets") or [
        f"Review {iv['role']} core fundamentals (Python/JS, SQL joins & indexing, REST API status codes).",
        "Be ready to walk through KisanDirect's JWT authentication flow, SQLAlchemy models, and Razorpay webhook/checkout verification.",
        "Explain StockSense India's Gemini API retry + fallback caching strategy when external APIs fail.",
        "Explain your ROPODS internship workflow: how AI-assisted Pytest/Appium generation cut manual prep by ~90% and how you debugged Appium locator failures.",
        f"Prepare 2 smart questions to ask {iv['company']} about team engineering workflow and onboarding.",
    ]
    prep_text = "\n".join(f"• {b}" for b in bullets)

    with db.connect() as conn:
        conn.execute("UPDATE interviews SET prep_notes = ? WHERE id = ?", (prep_text, interview_id))
    db.log_application_event("interview_prep_generated", f"Generated prep notes for {iv['company']} ({iv['role']}).", opp_id=iv.get("opportunity_id"))
    return {"ok": True, "interview_id": interview_id, "prep_notes": prep_text}
