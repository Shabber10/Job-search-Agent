"""Deterministic + LLM-assisted job eligibility, salary, and skill matcher."""

from __future__ import annotations

import re
from typing import Any

from app.llm_client import llm_client
from app.profile_facts import CANDIDATE_FACTS

SALARY_MEETS_TARGET = "Disclosed — meets target"
SALARY_SECONDARY = "Disclosed — secondary"
SALARY_BELOW_TARGET = "Disclosed — below target"
SALARY_NOT_DISCLOSED = "Not disclosed — verify with recruiter"

KNOWN_SKILLS = [
    "python", "flask", "django", "fastapi", "sql", "mysql", "postgresql", "sqlite",
    "javascript", "typescript", "react", "next.js", "nextjs", "node.js", "nodejs",
    "express", "html", "css", "tailwind", "git", "github", "genai", "llm", "gemini",
    "openai", "rag", "langchain", "pytest", "appium", "selenium", "rest api",
    "react native", "kotlin", "docker",
]

SENIOR_PATTERNS = [
    r"\b([2-9]|1\d)\+\s*years?\b",
    r"\bminimum\s*([2-9]|1\d)\s*years?\b",
    r"\b(senior|staff|principal|lead|architect|manager)\b",
]

NON_INDIA_PATTERNS = [
    r"\bus\s*only\b",
    r"\busa\s*only\b",
    r"\bunited states\b",
    r"\buk\s*only\b",
    r"\beu\s*only\b",
    r"\beurope\s*only\b",
    r"\bcanada\s*only\b",
    r"\bnorth america\s*only\b",
    r"\bus citizen\b",
    r"\bwork authorization in the us\b",
]


MNC_HINTS = (
    "tcs", "infosys", "wipro", "cognizant", "accenture", "capgemini", "ibm",
    "deloitte", "bain", "qualcomm", "apple", "fujitsu", "ntt data", "tech mahindra",
    "hcl", "oracle", "sap", "microsoft", "amazon", "google", "iopex",
)


def classify_salary(
    salary_raw: str,
    post_type: str = "job",
    location: str = "",
    company: str = "",
) -> str:
    """Classify disclosed/undisclosed compensation against Shabber's location & MNC rules."""
    text = (salary_raw or "").lower().strip()
    if not text or any(k in text for k in ["not disclosed", "undisclosed", "competitive", "n/a", "negotiable"]):
        return SALARY_NOT_DISCLOSED

    loc_low = (location or "").lower()
    comp_low = (company or "").lower()
    is_hyd = "hyderabad" in loc_low
    is_metro = any(c in loc_low for c in ("hyderabad", "bengaluru", "bangalore", "chennai"))
    is_mnc = any(m in comp_low for m in MNC_HINTS)

    def _classify_lpa(top_lpa: float) -> str:
        if is_hyd and top_lpa >= 3.5:
            return SALARY_MEETS_TARGET
        if (is_metro or is_mnc) and top_lpa >= 4.0:
            return SALARY_MEETS_TARGET
        if top_lpa >= 6.0:
            return SALARY_MEETS_TARGET
        if top_lpa >= 5.0:
            return SALARY_SECONDARY
        return SALARY_BELOW_TARGET

    # Hourly INR (e.g., "₹300/hr", "200 - 500 inr/hour", "rs 250 per hour")
    hourly_match = re.findall(r"(?:₹|rs\.?|inr)?\s*(\d{2,5})\s*(?:-|to)?\s*(\d{2,5})?\s*(?:/\s*hr|/hour|per\s*hour|hourly)", text)
    if hourly_match:
        nums = [int(x) for pair in hourly_match for x in pair if x]
        top = max(nums) if nums else 0
        if top >= 200:
            return SALARY_MEETS_TARGET
        return SALARY_BELOW_TARGET

    # USD hourly (e.g., "$5/hr" ~ ₹420/hr, "$3/hr" ~ ₹250/hr)
    usd_hr = re.findall(r"\$\s*(\d+(?:\.\d+)?)\s*(?:-|to)?\s*(\d+(?:\.\d+)?)?\s*(?:/\s*hr|/hour|per\s*hour|hourly)?", text)
    if usd_hr and ("hr" in text or "hour" in text or post_type == "freelance"):
        nums = [float(x) for pair in usd_hr for x in pair if x]
        top_inr = (max(nums) if nums else 0) * 84
        if top_inr >= 200:
            return SALARY_MEETS_TARGET
        return SALARY_BELOW_TARGET

    # LPA (e.g., "6 lpa", "5 - 7 lpa", "6.5 lpa")
    lpa_match = re.findall(r"(\d+(?:\.\d+)?)\s*(?:-|to)?\s*(\d+(?:\.\d+)?)?\s*lpa", text)
    if lpa_match:
        nums = [float(x) for pair in lpa_match for x in pair if x]
        top_lpa = max(nums) if nums else 0.0
        return _classify_lpa(top_lpa)

    # Monthly INR (e.g., "₹50,000/month", "45k per month")
    monthly_match = re.findall(r"(?:₹|rs\.?|inr)?\s*(\d{2,3}(?:,\d{3})+|\d{2,3}k|\d{5,6})\s*(?:/\s*mo|per\s*month|/month|pm)", text)
    if monthly_match:
        vals = []
        for m in monthly_match:
            clean = m.replace(",", "")
            if clean.endswith("k"):
                vals.append(float(clean[:-1]) * 1000)
            else:
                vals.append(float(clean))
        annual_lpa = (max(vals) * 12) / 100000.0
        return _classify_lpa(annual_lpa)

    return SALARY_NOT_DISCLOSED


def _deterministic_score(opp: dict[str, Any], profile: dict[str, Any] | None = None) -> dict[str, Any]:
    title = (opp.get("title") or "").lower()
    desc = (opp.get("raw_description") or "").lower()
    loc = (opp.get("location") or "").lower()
    combined = f"{title}\n{loc}\n{desc}"

    # Outside-India / US-only check (no passport/visa currently)
    is_outside_india = any(re.search(pat, combined) for pat in NON_INDIA_PATTERNS) and ("india" not in loc)

    # Seniority check
    is_senior = any(re.search(pat, combined) for pat in SENIOR_PATTERNS)
    fresher_ok = any(k in combined for k in ["fresher", "2026", "0-1", "0 - 1", "entry level", "entry-level", "junior", "graduate", "intern"])

    if is_outside_india:
        eligibility = "Outside India / US-EU-UK restricted (no visa)"
        senior_penalty = 60
    elif is_senior and not fresher_ok:
        eligibility = "Likely experienced-only — verify before applying"
        senior_penalty = 35
    elif fresher_ok:
        eligibility = "Fresher / 2026 graduate eligible"
        senior_penalty = 0
    else:
        eligibility = "Verify 2026 fresher eligibility"
        senior_penalty = 5

    # QA Automation filter: only keep high if Python or AI is central
    is_qa = any(k in title for k in ["qa", "test", "sdet", "quality assurance"])
    qa_has_python_ai = ("python" in combined) or ("ai" in combined) or ("llm" in combined)
    qa_penalty = 25 if (is_qa and not qa_has_python_ai) else 0

    skill_pool = list(KNOWN_SKILLS)
    if profile and isinstance(profile.get("skills"), dict):
        for csv_val in profile["skills"].values():
            for s in str(csv_val or "").split(","):
                tok = s.strip().lower()
                if tok and tok not in skill_pool and len(tok) > 1:
                    skill_pool.append(tok)

    matched_skills = [s for s in skill_pool if re.search(rf"\b{re.escape(s)}\b", combined)]

    role_bonus = 0
    if any(k in title for k in ["python", "backend", "full stack", "fullstack", "ai", "genai", "ml", "software engineer", "react", "developer"]):
        role_bonus = 25

    skill_score = min(len(matched_skills) * 8, 55)
    raw_score = max(0, min(100, 20 + role_bonus + skill_score - senior_penalty - qa_penalty))

    salary_label = classify_salary(
        opp.get("salary_raw", ""),
        opp.get("post_type", "job"),
        opp.get("location", ""),
        opp.get("company_or_client", ""),
    )
    if salary_label == SALARY_BELOW_TARGET:
        raw_score = max(0, raw_score - 25)

    reasons = []
    if matched_skills:
        reasons.append(f"Matched skills: {', '.join(matched_skills[:8])}")
    if role_bonus:
        reasons.append("Role aligns with Python/Full-Stack/AI target profile")
    if is_qa and not qa_has_python_ai:
        reasons.append("QA role without Python/AI focus (deprioritized)")

    gaps = []
    if is_senior and not fresher_ok:
        gaps.append("Appears to require 2+ years experience")
    for beg in ["pytest", "appium", "selenium", "langchain", "rag"]:
        if beg in combined:
            gaps.append(f"{beg.title()} is currently beginner-level in profile")

    return {
        "salary_label": salary_label,
        "eligibility_status": eligibility,
        "required_skills": matched_skills[:10],
        "optional_skills": [],
        "match_score": raw_score,
        "match_reasons": reasons or ["General entry-level tech match"],
        "skill_gaps": gaps,
    }


async def score_opportunity(opp: dict[str, Any], profile: dict[str, Any] | None = None) -> dict[str, Any]:
    """Score an opportunity using deterministic rules, refined by LLM when configured."""
    prof = profile or CANDIDATE_FACTS
    base = _deterministic_score(opp, prof)
    if not llm_client.is_configured():
        return base

    skills_dict = prof.get("skills") or {}
    skills_str = "; ".join(f"{k}: {v}" for k, v in skills_dict.items() if v)
    prefs = prof.get("preferences") or {}
    cand_name = (prof.get("name") or "Candidate").title()
    grad_year = prefs.get("graduation_year") or "2026"
    intern = prof.get("internship") or {}
    intern_summary = f"{intern.get('role', '')} at {intern.get('company', '')}" if intern.get("company") else "Fresher / Projects"
    prompt = f"""You are evaluating a job/freelance opportunity for {cand_name} ({grad_year} graduate).
Candidate facts:
- Verified skills: {skills_str or 'Python, SQL, JavaScript'}
- Experience: {intern_summary}; {len(prof.get('projects') or [])} projects.
- Target: Full-time >=6 LPA (metro/MNC >=4 LPA, home city >=3.5 LPA), Freelance >=200 INR/hr, or Not Disclosed.
- Location: {prof.get('location', 'India')}; {prof.get('relocation', 'Open to relocation within India')}. Reject or heavily penalize restricted outside-India roles.
- Never mark 2+ yr senior roles as high match for a fresher.

Opportunity:
Title: {opp.get('title')}
Company/Client: {opp.get('company_or_client')}
Type: {opp.get('post_type')}
Location: {opp.get('location')}
Salary Raw: {opp.get('salary_raw')}
Description:
{(opp.get('raw_description') or '')[:2500]}

Return JSON with exact keys:
{{
  "match_score": integer 0-100,
  "eligibility_status": "string",
  "required_skills": ["..."],
  "optional_skills": ["..."],
  "match_reasons": ["..."],
  "skill_gaps": ["..."]
}}"""

    llm_res = await llm_client.complete_json(prompt, tier="fast")
    if llm_res and isinstance(llm_res.get("match_score"), (int, float)):
        base["match_score"] = max(0, min(100, int(llm_res["match_score"])))
        for k in ("eligibility_status", "required_skills", "optional_skills", "match_reasons", "skill_gaps"):
            if llm_res.get(k):
                base[k] = llm_res[k]
    return base
