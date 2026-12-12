"""Application eligibility & safety evaluator before any automated action."""

from __future__ import annotations

import re
from typing import Any

from app.matcher import _deterministic_score, classify_salary


def assess_application_readiness(opp: dict[str, Any], permissions: dict[str, Any]) -> dict[str, Any]:
    """Evaluate eligibility, quality, and safety rules for an opportunity."""
    reasons: list[str] = []
    escalations: list[str] = []

    if not permissions.get("include_freelance", True) and opp.get("post_type") in ("freelance", "social_post"):
        return {"eligible": False, "escalate": False, "reasons": ["Freelance gigs disabled in Auto-Apply Settings."], "escalations": []}

    elig_text = opp.get("eligibility_status") or _deterministic_score(opp).get("eligibility_status", "")
    if "Outside India" in elig_text or "Visa" in elig_text:
        return {"eligible": False, "escalate": False, "reasons": [elig_text], "escalations": []}
    if "Requires experienced" in elig_text or "Senior" in elig_text:
        return {"eligible": False, "escalate": False, "reasons": [elig_text], "escalations": []}

    raw = f"{opp.get('title', '')} {opp.get('raw_description', '')}".lower()
    if int(opp.get("match_score") or 0) < 50:
        return {"eligible": False, "escalate": False, "reasons": [f"Match score {opp.get('match_score', 0)}% is below 50% threshold."], "escalations": []}

    sal_label = classify_salary(
        opp.get("salary_raw", ""),
        opp.get("post_type", "job"),
        opp.get("location", ""),
        opp.get("company_or_client", ""),
    )
    if sal_label.startswith("Below"):
        return {"eligible": False, "escalate": False, "reasons": [sal_label], "escalations": []}

    # Safety & exception checks -> escalate to Pending Review instead of auto-submitting
    if "bond" in raw or "service agreement" in raw:
        escalations.append("Service agreement / bond mentioned — confirm terms before applying.")
    if "captcha" in raw or "cloudflare" in raw or "turnstile" in raw:
        escalations.append("Anti-bot / CAPTCHA gate detected — manual completion required.")
    if "google.com/forms" in (opp.get("url") or "").lower() or "docs.google.com/forms" in (opp.get("url") or "").lower():
        escalations.append("External Google Form requires manual field verification & submission.")

    url = (opp.get("url") or "").lower()
    if any(dom in url for dom in ("linkedin.com", "naukri.com", "internshala.com", "tcsion.com", "ycombinator.com", "atoz.amazon")):
        escalations.append("External portal requires authenticated user review/submission (Level 2 safety gate).")

    reasons.append(f"Eligible ({elig_text}) | Match {opp.get('match_score', 0)}% | {sal_label}")
    return {
        "eligible": True,
        "escalate": bool(escalations),
        "reasons": reasons,
        "escalations": escalations,
    }
