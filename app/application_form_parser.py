"""Detects form fields, file upload inputs, and CAPTCHA/login gates on application pages."""

from __future__ import annotations

from typing import Any

from app.answer_generator import generate_answer


async def parse_application_form(url: str, opp: dict[str, Any] | None = None) -> dict[str, Any]:
    """Inspect a target application URL in Playwright and map detected fields to verified answers."""
    from playwright.async_api import async_playwright

    if not url or not url.startswith("http"):
        return {"ok": False, "blocked_reason": "Invalid or missing application URL.", "fields": [], "unknown_questions": []}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=20000)
            await page.wait_for_timeout(1200)
            info = await page.evaluate("""() => {
                const bodyText = (document.body?.innerText || '').toLowerCase();
                const hasCaptcha = Boolean(
                    document.querySelector('iframe[src*="recaptcha"], iframe[src*="hcaptcha"], iframe[src*="turnstile"], .g-recaptcha, .cf-turnstile')
                ) || bodyText.includes('verify you are human') || bodyText.includes('captcha');
                const hasLoginWall = bodyText.includes('sign in to apply') || bodyText.includes('log in to continue') || Boolean(document.querySelector('input[type="password"]'));

                const fields = [];
                const inputs = Array.from(document.querySelectorAll('input, textarea, select'));
                inputs.forEach(el => {
                    const type = (el.getAttribute('type') || el.tagName || '').toLowerCase();
                    if (type === 'hidden' || type === 'submit' || type === 'button') return;
                    let label = el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.getAttribute('name') || '';
                    if (el.id) {
                        const lbl = document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
                        if (lbl && lbl.innerText) label = lbl.innerText.trim();
                    }
                    if (!label) {
                        const parentLbl = el.closest('label');
                        if (parentLbl) label = parentLbl.innerText.trim();
                    }
                    fields.push({
                        tag: el.tagName.toLowerCase(),
                        type,
                        name: el.getAttribute('name') || el.id || '',
                        label: (label || 'Unnamed field').slice(0, 140),
                        required: el.hasAttribute('required') || el.getAttribute('aria-required') === 'true',
                    });
                });
                return { title: document.title || '', hasCaptcha, hasLoginWall, fields };
            }""")
        except Exception as exc:
            await browser.close()
            return {"ok": False, "blocked_reason": f"Could not load form: {exc}", "fields": [], "unknown_questions": []}
        await browser.close()

    mapped_fields: list[dict[str, Any]] = []
    unknown_questions: list[str] = []
    for f in info.get("fields", []):
        if f["type"] == "file":
            mapped_fields.append({**f, "answer": "<Attach tailored PDF>", "needs_user_input": False})
            continue
        ans = generate_answer(f["label"], opp)
        mapped_fields.append({**f, "answer": ans["answer"], "needs_user_input": ans["needs_user_input"]})
        if ans["needs_user_input"] and f["required"]:
            unknown_questions.append(f["label"])

    blocked_reason = ""
    if info.get("hasCaptcha"):
        blocked_reason = "CAPTCHA / anti-bot gate detected — escalated to Pending Review."
    elif info.get("hasLoginWall"):
        blocked_reason = "Login wall detected — sign in via browser or apply manually."
    elif unknown_questions:
        blocked_reason = f"Unknown required questions detected: {', '.join(unknown_questions[:3])}"

    return {
        "ok": True,
        "page_title": info.get("title", ""),
        "has_captcha": bool(info.get("hasCaptcha")),
        "has_login_wall": bool(info.get("hasLoginWall")),
        "blocked_reason": blocked_reason,
        "fields": mapped_fields,
        "unknown_questions": unknown_questions,
    }
