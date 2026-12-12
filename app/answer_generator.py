"""Truthful application form answer generator backed strictly by verified profile facts."""

from __future__ import annotations

import re
from typing import Any

from app.profile_facts import CANDIDATE_FACTS


STANDARD_ANSWERS: list[tuple[str, str]] = [
    (r"(full\s*name|your\s*name)", CANDIDATE_FACTS["name"]),
    (r"(email|mail\s*id)", CANDIDATE_FACTS["email"]),
    (r"(phone|mobile|contact\s*number)", CANDIDATE_FACTS["phone"]),
    (r"(current\s*location|city)", "Hyderabad, Telangana, India"),
    (r"(relocat|willing\s*to\s*relocate)", "Yes, open to relocation anywhere in India for suitable roles."),
    (r"(graduation\s*year|year\s*of\s*completion|batch)", "2026"),
    (r"(cgpa|percentage|gpa|ug%)", "7.26 / 10 (No Backlogs)"),
    (r"(backlog|arrear)", "No backlogs"),
    (r"(degree|qualification|highest\s*degree|specialization)", "B.Tech in Computer Science Engineering (Parul University, 2026)"),
    (r"(github)", CANDIDATE_FACTS["github"]),
    (r"(linkedin)", CANDIDATE_FACTS["linkedin"]),
    (r"(portfolio|website)", CANDIDATE_FACTS["portfolio"]),
    (r"(internship|experience)", "AI Automation Intern at ROPODS (SoC Optimum Pvt. Ltd., Jan–Apr 2026): Python, Pytest, Appium, Git/GitHub (~90% manual test-prep time saved)."),
    (r"(notice\s*period|available\s*to\s*join|immediate)", "Available immediately (2026 graduate, fresher)."),
]


def generate_answer(question: str, opp: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a verified answer if known, or escalate unknown/sensitive questions."""
    q_low = (question or "").strip().lower()
    if any(sens in q_low for sens in ("passport", "aadhaar", "pan card", "salary slip", "bank account", "ctc drawn")):
        return {
            "question": question,
            "answer": "",
            "needs_user_input": True,
            "reason": "Sensitive or non-applicable fresher question — requires manual review.",
        }

    for pattern, ans in STANDARD_ANSWERS:
        if re.search(pattern, q_low):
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
