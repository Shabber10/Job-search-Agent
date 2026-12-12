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

    async with httpx.AsyncClient(headers=headers, timeout=15) as client:
        u_resp = await client.get(f"https://api.github.com/users/{clean_user}")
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
