"""Fetch full job page text and extract structured Job, Eligibility, and Company/Interview details."""

from __future__ import annotations

import re
from typing import Any
from bs4 import BeautifulSoup
import httpx

from app.config import settings
from app.llm_client import llm_client


async def _fetch_page_text(url: str) -> str:
    """Fetch full job description text via HTTP first, falling back to Playwright if needed."""
    try:
        async with httpx.AsyncClient(
            timeout=15.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        ) as client:
            resp = await client.get(url)
            if resp.status_code == 200 and len(resp.text) > 500:
                soup = BeautifulSoup(resp.text, "html.parser")
                for tag in soup(["script", "style", "nav", "footer"]):
                    tag.decompose()
                text = " ".join(soup.get_text(" ").split())
                if len(text) > 300 and "sign in" not in text[:300].lower():
                    return text[:7000]
    except Exception:
        pass

    try:
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            ctx = await p.chromium.launch_persistent_context(
                user_data_dir=str(settings.browser_profile_dir),
                channel="chrome",
                headless=True,
            )
            page = await ctx.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=25000)
            await page.wait_for_timeout(3000)
            text = await page.locator("main").inner_text() if await page.locator("main").count() else await page.inner_text("body")
            await ctx.close()
            return " ".join(text.split())[:7000]
    except Exception:
        return ""


async def extract_full_job_details(opp: dict[str, Any]) -> dict[str, Any]:
    """Fetch full job description + extract eligibility, bond, skills, and interview rounds."""
    raw_text = opp.get("raw_description") or ""
    if len(raw_text) < 400 and opp.get("url"):
        fetched = await _fetch_page_text(opp["url"])
        if len(fetched) > len(raw_text):
            raw_text = fetched

    marker = raw_text.find("About the job")
    if marker != -1:
        raw_text = raw_text[marker:]

    work_mode = opp.get("work_mode", "Not specified")
    low = raw_text.lower()
    if "work from office" in low or "on-site" in low or "onsite" in low or "in-person" in low:
        work_mode = "On-site"
    elif "hybrid" in low:
        work_mode = "Hybrid"
    elif "remote" in low or "work from home" in low:
        work_mode = "Remote"

    bond_match = re.search(r"(\d+\s*[-]?\s*year[s]?\s*(?:bond|service agreement))", raw_text, re.I)
    exp_match = re.search(r"(fresh\s*graduates?[^.;\n]{0,40}|0\s*[-–to]+\s*[12]\s*years?)", raw_text, re.I)
    pct_match = re.search(r"(?:minimum|min\.?)\s*(\d{2}\s*%[^.;\n]{0,30})", raw_text, re.I)
    grad_match = re.search(r"(202[4-7](?:\s*[-–to/]+\s*202[5-7])?)", raw_text)
    site_match = re.search(r"https?://(?!www\.linkedin\.com)[^\s\"'<>]+", raw_text)
    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", raw_text)
    phone_match = re.search(r"(?:\+91[\s-]?)?[6-9]\d{9}", raw_text)
    li_person_match = re.search(r"https?://(?:www\.|in\.)?linkedin\.com/in/[A-Za-z0-9_-]+", raw_text)
    interview_mode = "Offline" if "offline" in low or "face to face" in low or "in-person interview" in low else ("Online" if "online interview" in low or "virtual" in low else "Not specified")

    fallback = {
        "overview": raw_text[:700] or "Details not fully available on public card. Open post to inspect.",
        "responsibilities": [s.strip() for s in re.split(r"(?<=[.!?])\s+", raw_text[:1500]) if 35 < len(s.strip()) < 180][:5],
        "eligibility": {
            "education": "B.Tech / B.E / CS / IT" if "b.tech" in low or "graduate" in low else "Not specified",
            "graduation_years": grad_match.group(1) if grad_match else "Not specified",
            "percentage_cutoff": pct_match.group(1) if pct_match else "Not specified",
            "experience": exp_match.group(1) if exp_match else opp.get("eligibility_status", "Verify"),
        },
        "primary_skills": opp.get("required_skills", []),
        "secondary_skills": opp.get("optional_skills", []),
        "job_details": {
            "work_mode": work_mode,
            "interview_mode": interview_mode,
            "bond_or_agreement": bond_match.group(1) if bond_match else "Not mentioned",
            "drive_or_deadline_note": opp.get("deadline") or "Not mentioned",
        },
        "company_info": {
            "company": opp.get("company_or_client", "Unknown"),
            "website": site_match.group(0) if site_match else "",
            "hiring_process": "See overview / open post for interview rounds",
            "interview_rounds": [],
        },
        "recruiter_contact": {
            "name": opp.get("company_or_client", "") if opp.get("post_type") == "social_post" else "",
            "email": email_match.group(0) if email_match else "",
            "phone": phone_match.group(0) if phone_match else "",
            "linkedin_url": li_person_match.group(0) if li_person_match else "",
        },
        "raw_text": raw_text[:5000],
    }

    if not llm_client.is_configured() or not raw_text:
        return fallback

    prompt = f"""Extract structured job, eligibility, bond, and hiring/interview details from this job posting.
Do NOT invent facts not in the text (use "Not mentioned" if absent).

Title: {opp.get('title')}
Company: {opp.get('company_or_client')}
Location: {opp.get('location')}
Text:
{raw_text[:5500]}

Return JSON with exact structure:
{{
  "overview": "2-3 sentence summary of the role and what the company expects",
  "responsibilities": ["bullet 1", "bullet 2"],
  "eligibility": {{
    "education": "e.g. B.Tech / B.E / MCA / All branches or Not mentioned",
    "graduation_years": "e.g. 2024-2026 or Not mentioned",
    "percentage_cutoff": "e.g. 65% / 70% or Not mentioned",
    "experience": "e.g. Fresher (0-1 yr) or 1+ yrs"
  }},
  "primary_skills": ["skill1", "skill2"],
  "secondary_skills": ["skill1", "skill2"],
  "job_details": {{
    "work_mode": "On-site / Hybrid / Remote",
    "interview_mode": "Offline / Online / Not mentioned",
    "bond_or_agreement": "e.g. 2 Years / 3 Years / None / Not mentioned",
    "drive_or_deadline_note": "walk-in drive dates, gender/location notes, or Not mentioned"
  }},
  "company_info": {{
    "company": "{opp.get('company_or_client')}",
    "website": "URL if found or empty string",
    "hiring_process": "how they hire (e.g. same-day drive, online test + tech rounds, etc.)",
    "interview_rounds": ["Round 1: ...", "Round 2: ..."]
  }},
  "recruiter_contact": {{
    "name": "recruiter or poster name if mentioned, else empty string",
    "email": "email if mentioned, else empty string",
    "phone": "phone if mentioned, else empty string",
    "linkedin_url": "linkedin.com/in/... URL if mentioned, else empty string"
  }}
}}"""

    res = await llm_client.complete_json(prompt, tier="fast")
    if res and isinstance(res, dict) and res.get("overview"):
        res["raw_text"] = raw_text[:5000]
        return res
    return fallback
