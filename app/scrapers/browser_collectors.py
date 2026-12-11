"""Authenticated Playwright collectors for LinkedIn, Naukri, Internshala, and Upwork."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote_plus
from app.config import settings
from app.scrapers.base import RawOpportunity, is_relevant_text


def _find_chrome_exe() -> str | None:
    candidates = [
        shutil.which("chrome"),
        shutil.which("chrome.exe"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]
    for c in candidates:
        if c and Path(c).exists():
            return str(c)
    return None


async def open_login_browser(url: str = "https://www.linkedin.com/login") -> None:
    """Launch a visible Chrome window with the persistent browser_profile directory."""
    chrome_exe = _find_chrome_exe()
    if chrome_exe:
        subprocess.Popen(
            [
                chrome_exe,
                f"--user-data-dir={settings.browser_profile_dir}",
                "--new-window",
                url,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return

    from playwright.async_api import async_playwright

    try:
        async with async_playwright() as p:
            ctx = await p.chromium.launch_persistent_context(
                user_data_dir=str(settings.browser_profile_dir),
                channel="chrome",
                headless=False,
                viewport={"width": 1280, "height": 860},
            )
            page = ctx.pages[0] if ctx.pages else await ctx.new_page()
            await page.bring_to_front()
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_event("close", timeout=0)
            await ctx.close()
    except Exception:
        return


async def collect_browser_sources(
    sources: list[str] | None = None,
) -> tuple[list[RawOpportunity], list[str]]:
    """Collect jobs & hiring posts using the persistent authenticated browser profile."""
    from playwright.async_api import async_playwright

    selected = set(sources or ["linkedin_jobs", "linkedin_posts", "naukri", "internshala", "upwork"])
    collected: list[RawOpportunity] = []
    warnings: list[str] = []

    try:
        async with async_playwright() as p:
            ctx = await p.chromium.launch_persistent_context(
                user_data_dir=str(settings.browser_profile_dir),
                channel="chrome",
                headless=True,
            )
            page = await ctx.new_page()

            if "linkedin_jobs" in selected:
                try:
                    q = quote_plus("Python OR Full Stack OR GenAI Fresher")
                    await page.goto(
                        f"https://www.linkedin.com/jobs/search/?keywords={q}&location=India&f_E=1%2C2",
                        wait_until="domcontentloaded",
                        timeout=20000,
                    )
                    await page.wait_for_timeout(2500)
                    if "login" in page.url or "authwall" in page.url:
                        warnings.append("LinkedIn Jobs: Login required (click 'Open Browser for Login' in dashboard).")
                    else:
                        cards = await page.locator("li.jobs-search-results__list-item, div.base-card").all()
                        for card in cards[:20]:
                            title = (await card.locator("a.job-card-list__title, h3").first.inner_text()).strip()
                            company = (await card.locator("span.job-card-container__primary-description, h4").first.inner_text()).strip()
                            href = await card.locator("a").first.get_attribute("href") or ""
                            if href and title:
                                clean_url = href.split("?")[0]
                                collected.append(
                                    RawOpportunity(
                                        source="LinkedIn Jobs",
                                        post_type="job",
                                        title=title,
                                        company_or_client=company,
                                        url=clean_url if clean_url.startswith("http") else f"https://www.linkedin.com{clean_url}",
                                        location="India",
                                        raw_description=f"{title} at {company}",
                                    )
                                )
                except Exception as exc:
                    warnings.append(f"LinkedIn Jobs skipped: {exc}")

            if "linkedin_posts" in selected:
                try:
                    q = quote_plus('hiring python OR react OR "full stack" OR genai fresher OR 2026 OR freelance')
                    await page.goto(
                        f"https://www.linkedin.com/search/results/content/?keywords={q}&sortBy=%22date_posted%22",
                        wait_until="domcontentloaded",
                        timeout=25000,
                    )
                    await page.wait_for_timeout(4500)
                    if "login" in page.url or "authwall" in page.url:
                        warnings.append("LinkedIn Posts: Login required.")
                    else:
                        posts = await page.locator('div[role="listitem"], div.feed-shared-update-v2').all()
                        for idx, post in enumerate(posts[:20]):
                            text = (await post.inner_text()).strip()
                            if len(text) < 40 or not is_relevant_text(text):
                                continue
                            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
                            poster = lines[0][:80] if lines else "LinkedIn Poster"
                            title = next((ln[:140] for ln in lines if len(ln) > 25), f"LinkedIn Hiring Post #{idx+1}")
                            post_link = ""
                            link_loc = post.locator('a[href*="/feed/update/"], a[href*="/posts/"]').first
                            if await link_loc.count():
                                post_link = await link_loc.get_attribute("href") or ""
                            if post_link and not post_link.startswith("http"):
                                post_link = f"https://www.linkedin.com{post_link}"
                            collected.append(
                                RawOpportunity(
                                    source="LinkedIn Posts",
                                    post_type="social_post",
                                    title=title,
                                    company_or_client=poster,
                                    url=post_link.split("?")[0] if post_link else f"{page.url}#post-{idx}",
                                    location="India / Remote",
                                    raw_description=text[:3000],
                                )
                            )
                except Exception as exc:
                    warnings.append(f"LinkedIn Posts skipped: {exc}")

            if "internshala" in selected:
                try:
                    await page.goto(
                        "https://internshala.com/jobs/python-django,react,full-stack-development-jobs/",
                        wait_until="domcontentloaded",
                        timeout=20000,
                    )
                    await page.wait_for_timeout(2000)
                    cards = await page.locator("div.individual_internship").all()
                    for card in cards[:20]:
                        title = (await card.locator("a.job-title-href, h3").first.inner_text()).strip()
                        company = (await card.locator("p.company-name").first.inner_text()).strip()
                        href = await card.locator("a.job-title-href").first.get_attribute("href") or ""
                        sal = (await card.locator("span.desktop-text").first.inner_text()).strip() if await card.locator("span.desktop-text").count() else ""
                        if href and title:
                            collected.append(
                                RawOpportunity(
                                    source="Internshala",
                                    post_type="job",
                                    title=title,
                                    company_or_client=company,
                                    url=href if href.startswith("http") else f"https://internshala.com{href}",
                                    location="India / Remote",
                                    salary_raw=sal,
                                    raw_description=f"{title} at {company}. Compensation: {sal}",
                                )
                            )
                except Exception as exc:
                    warnings.append(f"Internshala skipped: {exc}")

            if "naukri" in selected:
                try:
                    await page.goto(
                        "https://www.naukri.com/python-react-fresher-jobs?experience=0",
                        wait_until="domcontentloaded",
                        timeout=20000,
                    )
                    await page.wait_for_timeout(2500)
                    cards = await page.locator("div.srp-jobtuple-wrapper").all()
                    for card in cards[:20]:
                        a = card.locator("a.title").first
                        title = (await a.inner_text()).strip()
                        href = await a.get_attribute("href") or ""
                        company = (await card.locator("a.comp-name").first.inner_text()).strip() if await card.locator("a.comp-name").count() else "Naukri Employer"
                        sal = (await card.locator("span.sal-wrap").first.inner_text()).strip() if await card.locator("span.sal-wrap").count() else ""
                        if href and title:
                            collected.append(
                                RawOpportunity(
                                    source="Naukri",
                                    post_type="job",
                                    title=title,
                                    company_or_client=company,
                                    url=href,
                                    location="India",
                                    salary_raw=sal,
                                    raw_description=f"{title} at {company}. Salary: {sal}",
                                )
                            )
                except Exception as exc:
                    warnings.append(f"Naukri skipped: {exc}")

            if "upwork" in selected:
                try:
                    q = quote_plus("python flask react ai")
                    await page.goto(
                        f"https://www.upwork.com/nx/search/jobs/?q={q}&sort=recency",
                        wait_until="domcontentloaded",
                        timeout=20000,
                    )
                    await page.wait_for_timeout(2500)
                    if "cloudflare" in (await page.title()).lower():
                        warnings.append("Upwork: Verification/CAPTCHA required in browser session.")
                    else:
                        cards = await page.locator("article.job-tile").all()
                        for card in cards[:15]:
                            a = card.locator("a[data-test='job-tile-title-link'], h2 a").first
                            title = (await a.inner_text()).strip()
                            href = await a.get_attribute("href") or ""
                            body = (await card.inner_text()).strip()
                            if href and title:
                                collected.append(
                                    RawOpportunity(
                                        source="Upwork",
                                        post_type="freelance",
                                        title=title,
                                        company_or_client="Upwork Client",
                                        url=href if href.startswith("http") else f"https://www.upwork.com{href}",
                                        location="Remote",
                                        work_mode="Remote",
                                        salary_raw=body[:200],
                                        raw_description=body[:3000],
                                    )
                                )
                except Exception as exc:
                    warnings.append(f"Upwork skipped: {exc}")

            await ctx.close()
    except Exception as exc:
        warnings.append(f"Playwright browser collector error: {exc}")

    return collected, warnings
