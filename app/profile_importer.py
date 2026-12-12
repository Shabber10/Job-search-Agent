"""Auto-import candidate identity and projects (with real Month-Year dates) from GitHub."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any

import httpx


def _fmt_month_year(iso_str: str | None) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%b %Y")
    except Exception:
        return ""


async def import_github_profile(username: str) -> dict[str, Any]:
    clean_user = (username or "").strip().rstrip("/").split("/")[-1]
    if not clean_user:
        return {"ok": False, "error": "Enter a valid GitHub username."}

    pat = os.getenv("GITHUB_PAT", "").strip()
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "CareerPilot-AI-JobPortal",
    }
    if pat:
        headers["Authorization"] = f"Bearer {pat}"

    async with httpx.AsyncClient(headers=headers, timeout=15, follow_redirects=True) as client:
        u_resp = await client.get(f"https://api.github.com/users/{clean_user}")
        if u_resp.status_code == 403 and not pat:
            # Fallback to public GitHub profile HTML when shared cloud IP hits unauthenticated API rate limit
            from bs4 import BeautifulSoup
            html_u = await client.get(
                f"https://github.com/{clean_user}?tab=repositories",
                headers={"Accept": "text/html,application/xhtml+xml", "User-Agent": "Mozilla/5.0"},
            )
            if html_u.status_code != 200:
                return {"ok": False, "error": f"GitHub user '{clean_user}' not found ({html_u.status_code})."}
            soup = BeautifulSoup(html_u.text, "html.parser")
            name_el = soup.select_one("span.p-name")
            loc_el = soup.select_one("li[itemprop='homeLocation'] span.p-label")
            projects: list[dict[str, Any]] = []
            langs: list[str] = []
            for li in soup.select("#user-repositories-list li")[:8]:
                if "fork" in (li.get_text(" ", strip=True).lower()[:80]):
                    continue
                a = li.select_one("h3 a")
                if not a:
                    continue
                r_name = a.get_text(strip=True)
                desc_el = li.select_one("p[itemprop='description']")
                lang_el = li.select_one("span[itemprop='programmingLanguage']")
                lang = lang_el.get_text(strip=True) if lang_el else ""
                if lang and lang not in langs:
                    langs.append(lang)
                time_el = li.select_one("relative-time")
                dt_label = _fmt_month_year(time_el.get("datetime")) if time_el else "2026"
                projects.append({
                    "id": r_name.lower().replace("-", "_").replace(" ", "_")[:24],
                    "name": r_name.replace("-", " ").replace("_", " ").title(),
                    "date": dt_label or "2026",
                    "stack": lang or "Software Engineering",
                    "url": f"https://github.com/{clean_user}/{r_name}",
                    "demo": "",
                    "tags": [lang.lower()] if lang else ["fullstack"],
                    "bullets": [desc_el.get_text(strip=True) if desc_el else f"{r_name} software project"],
                })
                if len(projects) >= 5:
                    break
            return {
                "ok": True,
                "name": (name_el.get_text(strip=True) if name_el else "") or clean_user,
                "location": loc_el.get_text(strip=True) if loc_el else "",
                "github": f"https://github.com/{clean_user}",
                "github_short": f"github.com/{clean_user}",
                "portfolio": "",
                "languages": ", ".join(langs),
                "projects": projects,
            }
        if u_resp.status_code != 200:
            return {"ok": False, "error": f"GitHub user '{clean_user}' not found ({u_resp.status_code})."}
        u = u_resp.json()

        r_resp = await client.get(f"https://api.github.com/users/{clean_user}/repos?sort=pushed&per_page=15")
        repos = r_resp.json() if r_resp.status_code == 200 else []

    projects: list[dict[str, Any]] = []
    langs: list[str] = []
    for repo in repos:
        if repo.get("fork"):
            continue
        lang = repo.get("language")
        if lang and lang not in langs:
            langs.append(lang)
        c_date = _fmt_month_year(repo.get("created_at"))
        p_date = _fmt_month_year(repo.get("pushed_at"))
        date_label = c_date if c_date == p_date or not p_date else f"{c_date} – {p_date}"
        desc = (repo.get("description") or f"{repo['name']} software project").strip()
        projects.append({
            "id": repo["name"].lower().replace("-", "_").replace(" ", "_")[:24],
            "name": repo["name"].replace("-", " ").replace("_", " ").title(),
            "date": date_label or "2026",
            "stack": lang or "Software Engineering",
            "url": repo.get("html_url", ""),
            "demo": repo.get("homepage") or "",
            "tags": [lang.lower()] if lang else ["fullstack"],
            "bullets": [desc],
        })
        if len(projects) >= 5:
            break

    return {
        "ok": True,
        "name": u.get("name") or clean_user,
        "location": u.get("location") or "",
        "github": u.get("html_url") or f"https://github.com/{clean_user}",
        "github_short": f"github.com/{clean_user}",
        "portfolio": u.get("blog") or "",
        "languages": ", ".join(langs),
        "projects": projects,
    }
