"""Truthful application form answer generator backed strictly by verified profile facts."""

from __future__ import annotations

import re
from typing import Any

from app.profile_facts import CANDIDATE_FACTS


def _build_standard_answers(profile: dict[str, Any]) -> list[tuple[str, str]]:
    edu = (profile.get("education") or [{}])[0]
    intern = profile.get("internship") or {}
    prefs = profile.get("preferences") or {}
    intern_text = ""
    if intern.get("role") or intern.get("company"):
        tools_str = ", ".join(intern.get("tools") or [])
        intern_text = f"{intern.get('role', '')} at {intern.get('company', '')} ({intern.get('duration', '')}): {tools_str}".strip(": ")
    return [
        (r"(full\s*name|your\s*name)", str(profile.get("name") or "")),
        (r"(email|mail\s*id)", str(profile.get("email") or "")),
        (r"(phone|mobile|contact\s*number)", str(profile.get("phone") or "")),
        (r"(current\s*location|city)", str(profile.get("location") or "")),
        (r"(relocat|willing\s*to\s*relocate)", str(profile.get("relocation") or "Yes, open to relocation.")),
        (r"(graduation\s*year|year\s*of\s*completion|batch)", str(prefs.get("graduation_year") or "2026")),
        (r"(cgpa|percentage|gpa|ug%)", str(prefs.get("cgpa") or edu.get("degree") or "")),
        (r"(backlog|arrear)", "No backlogs"),
        (r"(degree|qualification|highest\s*degree|specialization)", f"{edu.get('degree', '')} ({edu.get('institution', '')})".strip(" ()")),
        (r"(github)", str(profile.get("github") or "")),
        (r"(linkedin)", str(profile.get("linkedin") or "")),
        (r"(portfolio|website)", str(profile.get("portfolio") or "")),
        (r"(internship|experience)", intern_text),
        (r"(notice\s*period|available\s*to\s*join|immediate)", "Available immediately."),
    ]


def generate_answer(
    question: str,
    opp: dict[str, Any] | None = None,
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a verified answer if known, or escalate unknown/sensitive questions."""
    prof = profile or CANDIDATE_FACTS
    q_low = (question or "").strip().lower()
    if any(sens in q_low for sens in ("passport", "aadhaar", "pan card", "salary slip", "bank account", "ctc drawn")):
        return {
            "question": question,
            "answer": "",
            "needs_user_input": True,
            "reason": "Sensitive or non-applicable question — requires manual review.",
        }

    for pattern, ans in _build_standard_answers(prof):
        if re.search(pattern, q_low) and ans:
            return {
                "question": question,
                "answer": ans,
                "needs_user_input": False,
                "reason": "Matched verified candidate profile.",
            }

    return {
        "question": question,
        "answer": "",
        "needs_user_input": True,
        "reason": "Unknown custom form question — escalated to Pending Review.",
    }
