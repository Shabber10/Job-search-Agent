"""Official company career-portal collectors (Greenhouse, Lever, and Indian fresher boards)."""

from __future__ import annotations

import asyncio
import re
import httpx
from bs4 import BeautifulSoup

from app.scrapers.base import RawOpportunity, is_relevant_text

HEADERS = {"User-Agent": "ShabberJobAgent/1.0"}

GREENHOUSE_BOARDS = [
    ("Razorpay", "razorpaysoftwareprivatelimited"),
    ("Databricks", "databricks"),
    ("6sense", "6sense"),
    ("BrowserStack", "browserstack1"),
]

LEVER_BOARDS = [
    ("CRED", "cred"),
]

SKIP_TITLE_RE = re.compile(r"\b(senior|sr\.?|staff|principal|lead|manager|director|vp|head|architect|iii|iv|account|executive|sales|recruiter|designer|marketing|compliance|analyst|strategist|hr)\b", re.I)
ENG_TITLE_RE = re.compile(r"\b(engineer|developer|software|python|react|full.?stack|backend|frontend|ai|genai|ml|sde|intern|qa|automation|programmer|trainee)\b", re.I)
INDIA_LOC_RE = re.compile(r"\b(india|hyderabad|bengaluru|bangalore|chennai|pune|mumbai|delhi|noida|gurgaon|gurugram)\b", re.I)


async def fetch_greenhouse_india(limit_per_company: int = 15) -> list[RawOpportunity]:
    results: list[RawOpportunity] = []
    async with httpx.AsyncClient(timeout=8.0, headers=HEADERS) as client:
        resps = await asyncio.gather(
            *[client.get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true") for _, slug in GREENHOUSE_BOARDS],
            return_exceptions=True,
        )
        for (company, _), resp in zip(GREENHOUSE_BOARDS, resps):
            try:
                if isinstance(resp, Exception) or resp.status_code != 200:
                    continue
                jobs = resp.json().get("jobs", [])
                count = 0
                for j in jobs:
                    title = j.get("title") or ""
                    loc = (j.get("location") or {}).get("name") or ""
                    if SKIP_TITLE_RE.search(title) or not ENG_TITLE_RE.search(title):
                        continue
                    if not INDIA_LOC_RE.search(loc):
                        continue
                    content_html = j.get("content") or ""
                    text = BeautifulSoup(content_html, "html.parser").get_text(" ")
                    if not is_relevant_text(f"{title} {text}"):
                        continue
                    results.append(
                        RawOpportunity(
                            source=f"{company} Careers",
                            post_type="job",
                            title=title,
                            company_or_client=company,
                            url=j.get("absolute_url") or "",
                            location=loc,
                            work_mode="Remote" if "remote" in loc.lower() else "Onsite/Hybrid",
                            raw_description=" ".join(text.split())[:4000],
                        )
                    )
                    count += 1
                    if count >= limit_per_company:
                        break
            except Exception:
                continue
    return results


async def fetch_lever_india(limit_per_company: int = 15) -> list[RawOpportunity]:
    results: list[RawOpportunity] = []
    async with httpx.AsyncClient(timeout=8.0, headers=HEADERS) as client:
        resps = await asyncio.gather(
            *[client.get(f"https://api.lever.co/v0/postings/{slug}?mode=json") for _, slug in LEVER_BOARDS],
            return_exceptions=True,
        )
        for (company, _slug), resp in zip(LEVER_BOARDS, resps):
            try:
                if isinstance(resp, Exception) or resp.status_code != 200:
                    continue
                jobs = resp.json()
                count = 0
                for j in jobs:
                    title = j.get("text") or ""
                    loc = (j.get("categories") or {}).get("location") or ""
                    if SKIP_TITLE_RE.search(title) or not ENG_TITLE_RE.search(title):
                        continue
                    if not loc or not INDIA_LOC_RE.search(loc):
                        continue
                    desc = j.get("descriptionPlain") or ""
                    if not is_relevant_text(f"{title} {desc}"):
                        continue
                    results.append(
                        RawOpportunity(
                            source=f"{company} Careers",
                            post_type="job",
                            title=title,
                            company_or_client=company,
                            url=j.get("hostedUrl") or "",
                            location=loc or "Bengaluru, India",
                            work_mode="Onsite/Hybrid",
                            raw_description=desc[:4000],
                        )
                    )
                    count += 1
                    if count >= limit_per_company:
                        break
            except Exception:
                continue
    return results


async def fetch_careersat_tech(limit: int = 25) -> list[RawOpportunity]:
    results: list[RawOpportunity] = []
    seen: set[str] = set()
    urls = [
        "https://careersat.tech/jobs/skill/python",
        "https://careersat.tech/jobs/role/full-stack",
        "https://careersat.tech/jobs/role/ai-ml",
        "https://careersat.tech/jobs/in/hyderabad",
        "https://careersat.tech/jobs/in/bengaluru",
    ]
    try:
        async with httpx.AsyncClient(timeout=8.0, headers=HEADERS, follow_redirects=True) as client:
            resps = await asyncio.gather(*[client.get(u) for u in urls], return_exceptions=True)
            for resp in resps:
                if isinstance(resp, Exception) or resp.status_code != 200:
                    continue
                soup = BeautifulSoup(resp.text, "html.parser")
                for a in soup.find_all("a", href=True):
                    href = a["href"]
                    if not re.match(r"^(?:https://careersat\.tech)?/jobs/(?!in/|role/|skill/)[a-z0-9-]+", href):
                        continue
                    txt = " ".join(a.get_text(" ").split())
                    if len(txt) < 12 or SKIP_TITLE_RE.search(txt) or not ENG_TITLE_RE.search(txt):
                        continue
                    full_url = href if href.startswith("http") else f"https://careersat.tech{href}"
                    if full_url in seen:
                        continue
                    seen.add(full_url)
                    company = txt.split(" at ")[-1].strip()[:60] if " at " in txt else "Indian Tech Employer"
                    results.append(
                        RawOpportunity(
                            source="CareersAt.Tech",
                            post_type="job",
                            title=txt[:160],
                            company_or_client=company,
                            url=full_url,
                            location="India",
                            raw_description=txt,
                        )
                    )
                    if len(results) >= limit:
                        return results
    except Exception:
        pass
    return results


async def collect_company_portals() -> list[RawOpportunity]:
    batches = await asyncio.gather(
        fetch_greenhouse_india(),
        fetch_lever_india(),
        fetch_careersat_tech(),
        return_exceptions=True,
    )
    all_items: list[RawOpportunity] = []
    for batch in batches:
        if isinstance(batch, list):
            all_items.extend([i for i in batch if i.url])
    return all_items
