"""Human-in-the-loop Playwright guided application executor."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.config import settings
from app.profile_facts import CANDIDATE_FACTS


async def launch_guided_apply(opp: dict[str, Any]) -> dict[str, Any]:
    """Open the verified job URL in Chrome, pre-fill standard fields, and pause for user submit."""
    if not opp.get("user_verified"):
        raise ValueError("Application must be verified by the user before launching guided apply.")

    resume_path = opp.get("resume_pdf_path") or ""
    if not resume_path or not Path(resume_path).exists():
        raise FileNotFoundError("Tailored resume PDF not found. Please generate and verify it first.")

    from playwright.async_api import async_playwright

    prefilled: list[str] = []
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            user_data_dir=str(settings.browser_profile_dir),
            channel="chrome",
            headless=False,
            viewport={"width": 1280, "height": 880},
        )
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        await page.bring_to_front()
        await page.goto(opp["url"], wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(2000)

        # On LinkedIn job pages, click the Apply / Easy Apply button and follow any new tab
        if "linkedin.com/jobs/view" in page.url:
            try:
                apply_btn = page.locator("button.jobs-apply-button, a.jobs-apply-button, button:has-text('Easy Apply'), button:has-text('Apply')").first
                if await apply_btn.count() and await apply_btn.is_visible():
                    async with ctx.expect_page(timeout=6000) as new_page_info:
                        await apply_btn.click()
                    new_page = await new_page_info.value
                    await new_page.wait_for_load_state("domcontentloaded", timeout=20000)
                    page = new_page
                    await page.wait_for_timeout(1500)
            except Exception:
                pass

        # Best-effort safe pre-fill for common ATS/form inputs
        field_map = [
            ("input[name*='name' i], input[placeholder*='name' i]", CANDIDATE_FACTS["name"].title(), "name"),
            ("input[type='email'], input[name*='email' i]", CANDIDATE_FACTS["email"], "email"),
            ("input[type='tel'], input[name*='phone' i], input[name*='mobile' i]", CANDIDATE_FACTS["phone"], "phone"),
            ("input[name*='linkedin' i], input[placeholder*='linkedin' i]", CANDIDATE_FACTS["linkedin"], "linkedin"),
            ("input[name*='github' i], input[placeholder*='github' i]", CANDIDATE_FACTS["github"], "github"),
            ("input[name*='portfolio' i], input[name*='website' i]", CANDIDATE_FACTS["portfolio"], "portfolio"),
        ]
        for selector, value, label in field_map:
            try:
                loc = page.locator(selector).first
                if await loc.count() and await loc.is_visible() and not (await loc.input_value()):
                    await loc.fill(value)
                    prefilled.append(label)
            except Exception:
                pass

        # Best-effort resume file attachment
        try:
            file_input = page.locator("input[type='file']").first
            if await file_input.count():
                await file_input.set_input_files(resume_path)
                prefilled.append("resume_pdf")
        except Exception:
            pass

        # Leave browser open for Shabber to review, solve CAPTCHA, and click Submit
        await page.wait_for_event("close", timeout=0)
        await ctx.close()

    return {
        "status": "browser_closed_by_user",
        "prefilled_fields": prefilled,
    }
