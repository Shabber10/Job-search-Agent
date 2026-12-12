"""Public API & RSS/JSON collectors (no login required)."""

from __future__ import annotations

import asyncio
import httpx
from app.scrapers.base import RawOpportunity, is_relevant_text
from app.scrapers.company_portals import collect_company_portals

HEADERS = {"User-Agent": "ShabberJobAgent/1.0 (local personal job search)"}


async def fetch_remoteok(limit: int = 25) -> list[RawOpportunity]:
    results: list[RawOpportunity] = []
    try:
        async with httpx.AsyncClient(timeout=8.0, headers=HEADERS) as client:
            resp = await client.get("https://remoteok.com/api")
            resp.raise_for_status()
            data = resp.json()
            for item in data[1:]:
                if not isinstance(item, dict):
                    continue
                title = item.get("position") or ""
                desc = item.get("description") or ""
                tags = item.get("tags") or []
                if not is_relevant_text(f"{title} {' '.join(tags)} {desc}"):
                    continue
                sal_min = item.get("salary_min")
                sal_max = item.get("salary_max")
                salary_raw = f"${sal_min}-${sal_max}/yr" if sal_min and sal_max else ""
                results.append(
                    RawOpportunity(
                        source="RemoteOK",
                        post_type="job",
                        title=title,
                        company_or_client=item.get("company") or "RemoteOK Employer",
                        url=item.get("url") or f"https://remoteok.com/remote-jobs/{item.get('id')}",
                        location=item.get("location") or "Remote",
                        work_mode="Remote",
                        salary_raw=salary_raw,
                        raw_description=desc[:4000],
                        tags=tags,
                    )
                )
                if len(results) >= limit:
                    break
    except Exception:
        pass
    return results


async def fetch_remotive(limit: int = 25) -> list[RawOpportunity]:
    results: list[RawOpportunity] = []
    try:
        async with httpx.AsyncClient(timeout=8.0, headers=HEADERS) as client:
            resp = await client.get("https://remotive.com/api/remote-jobs?category=software-dev&limit=50")
            resp.raise_for_status()
            jobs = resp.json().get("jobs", [])
            for item in jobs:
                title = item.get("title") or ""
                desc = item.get("description") or ""
                if not is_relevant_text(f"{title} {desc}"):
                    continue
                results.append(
                    RawOpportunity(
                        source="Remotive",
                        post_type="job",
                        title=title,
                        company_or_client=item.get("company_name") or "Unknown",
                        url=item.get("url") or "",
                        location=item.get("candidate_required_location") or "Remote",
                        work_mode="Remote",
                        salary_raw=item.get("salary") or "",
                        raw_description=desc[:4000],
                    )
                )
                if len(results) >= limit:
                    break
    except Exception:
        pass
    return results


async def fetch_arbeitnow(limit: int = 25) -> list[RawOpportunity]:
    results: list[RawOpportunity] = []
    try:
        async with httpx.AsyncClient(timeout=8.0, headers=HEADERS) as client:
            resp = await client.get("https://www.arbeitnow.com/api/job-board-api")
            resp.raise_for_status()
            for item in resp.json().get("data", []):
                title = item.get("title") or ""
                desc = item.get("description") or ""
                if not is_relevant_text(f"{title} {desc}"):
                    continue
                results.append(
                    RawOpportunity(
                        source="Arbeitnow",
                        post_type="job",
                        title=title,
                        company_or_client=item.get("company_name") or "Unknown",
                        url=item.get("url") or "",
                        location=item.get("location") or "Remote",
                        work_mode="Remote" if item.get("remote") else "Onsite/Hybrid",
                        salary_raw="",
                        raw_description=desc[:4000],
                    )
                )
                if len(results) >= limit:
                    break
    except Exception:
        pass
    return results


async def fetch_reddit_hiring(limit: int = 25) -> list[RawOpportunity]:
    """Fetch [Hiring] freelance & dev posts from r/forhire and r/IndiaDevelopers."""
    results: list[RawOpportunity] = []
    subreddits = ["forhire", "IndiaDevelopers"]
    async with httpx.AsyncClient(timeout=8.0, headers=HEADERS) as client:
        for sub in subreddits:
            try:
                resp = await client.get(f"https://www.reddit.com/r/{sub}/new.json?limit=35")
                if resp.status_code != 200:
                    continue
                posts = resp.json().get("data", {}).get("children", [])
                for child in posts:
                    p = child.get("data", {})
                    title = p.get("title") or ""
                    selftext = p.get("selftext") or ""
                    if "[hiring]" not in title.lower() and "hiring" not in title.lower():
                        continue
                    if not is_relevant_text(f"{title} {selftext}"):
                        continue
                    results.append(
                        RawOpportunity(
                            source=f"Reddit r/{sub}",
                            post_type="freelance" if sub == "forhire" else "social_post",
                            title=title[:180],
                            company_or_client=f"u/{p.get('author', 'unknown')}",
                            url=f"https://www.reddit.com{p.get('permalink', '')}",
                            location="Remote / Online",
                            work_mode="Remote",
                            salary_raw=title,
                            raw_description=selftext[:4000],
                        )
                    )
                    if len(results) >= limit:
                        return results
            except Exception:
                continue
    return results


async def collect_all_public() -> list[RawOpportunity]:
    batches = await asyncio.gather(
        fetch_remoteok(),
        fetch_remotive(),
        fetch_arbeitnow(),
        fetch_reddit_hiring(),
        collect_company_portals(),
        return_exceptions=True,
    )
    all_items: list[RawOpportunity] = []
    for batch in batches:
        if isinstance(batch, list):
            all_items.extend([i for i in batch if i.url])
    return all_items
