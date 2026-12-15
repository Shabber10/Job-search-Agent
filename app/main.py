"""FastAPI backend + background scheduler for Shabber's Job & Freelance Agent."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.answer_generator import generate_answer
from app.application_orchestrator import run_application_pipeline
from app.application_verifier import verify_and_mark_applied
from app.applier import launch_guided_apply
from app.auth import (
    SESSION_COOKIE,
    create_session_token,
    hash_password,
    verify_password,
    verify_session_token,
)
from app.browser_apply_engine import prepare_browser_application
from app.chat_agent import confirm_pending_action, handle_chat_message
from app.followup_manager import draft_followup_message, list_followups, schedule_followup
from app.interview_manager import generate_interview_prep
from app.config import settings
from app.db import Database
from app.job_details import extract_full_job_details
from app.llm_client import llm_client
from app.matcher import score_opportunity
from app.notifier import is_email_configured, send_jobs_digest_email, send_password_reset_email, send_recruiter_application_email
from app.profile_facts import BLANK_PROFILE_TEMPLATE, get_active_profile
from app.profile_importer import import_github_profile
from app.resume_builder import generate_tailored_pdf
from app.scrapers.browser_collectors import collect_browser_sources, open_login_browser
from app.scrapers.public_boards import collect_all_public

db = Database()


def get_current_user(request: Request) -> dict[str, Any]:
    token = request.cookies.get(SESSION_COOKIE, "")
    payload = verify_session_token(token) if token else None
    if not payload:
        raise HTTPException(status_code=401, detail="Authentication required")
    user = db.get_user_by_id(int(payload["uid"]))
    if not user:
        raise HTTPException(status_code=401, detail="Session invalid")
    return user


def _set_session_cookie(response: Response, user_id: int, email: str) -> None:
    token = create_session_token(user_id, email)
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 14,
        path="/",
    )


class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str = ""


class LoginRequest(BaseModel):
    email: str
    password: str


class ProfileUpdateRequest(BaseModel):
    profile: dict[str, Any]
    is_complete: bool = True


class GitHubImportRequest(BaseModel):
    username: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    email: str
    otp: str
    new_password: str


class ScrapeRequest(BaseModel):
    include_public: bool = True
    browser_sources: list[str] = []
    use_llm_scoring: bool = False


class VerifyRequest(BaseModel):
    cover_letter: str | None = None
    notes: str | None = None


class MarkAppliedRequest(BaseModel):
    notes: str = ""


class LoginBrowserRequest(BaseModel):
    url: str = "https://www.linkedin.com/login"


class NotifyEmailRequest(BaseModel):
    min_score: int = 45
    limit: int = 15
    to_email: str | None = None


class RecruiterEmailRequest(BaseModel):
    to_email: str
    subject: str | None = None
    body: str | None = None


class ChatMessageRequest(BaseModel):
    message: str


class ConfirmActionRequest(BaseModel):
    approve: bool = True


class AutomationSettingsRequest(BaseModel):
    automation_level: str = "level2"
    daily_limit: int = 0
    ask_before_email: bool = True
    include_freelance: bool = True
    allowed_sources: list[str] = ["Company Portals", "Naukri", "Internshala", "LinkedIn", "Public Boards"]


class ResolveAttemptRequest(BaseModel):
    action: str = "submitted"  # "submitted" or "skipped"
    confirmation_text: str = ""
    confirmation_url: str = ""


class InterviewCreateRequest(BaseModel):
    opportunity_id: int | None = None
    company: str
    role: str
    scheduled_at: str = ""
    round_name: str = "Technical Round 1"
    prep_notes: str = ""


class AnswerQuestionRequest(BaseModel):
    opportunity_id: int | None = None
    question: str


async def run_discovery_pipeline(
    include_public: bool = True,
    browser_sources: list[str] | None = None,
    user_id: int = 1,
    use_llm_scoring: bool = False,
) -> dict[str, Any]:
    sources_used: list[str] = []
    if include_public:
        sources_used.extend(["RemoteOK", "Remotive", "Arbeitnow", "Reddit"])
    if browser_sources:
        sources_used.extend(browser_sources)

    profile = get_active_profile(db, user_id)
    run_id = db.log_scrape_start(sources_used, user_id=user_id)
    warnings: list[str] = []
    raw_items = []

    try:
        if include_public:
            raw_items.extend(await collect_all_public())
        if browser_sources:
            b_items, b_warnings = await collect_browser_sources(browser_sources)
            raw_items.extend(b_items)
            warnings.extend(b_warnings)

        # Skip already-known URLs before running LLM scoring
        known_urls = db.get_existing_urls(user_id=user_id)
        seen_batch: set[str] = set()
        new_items = []
        for item in raw_items:
            if item.url and item.url not in known_urls and item.url not in seen_batch:
                seen_batch.add(item.url)
                new_items.append(item)

        from app.matcher import _deterministic_score

        sem = asyncio.Semaphore(8)

        async def _score_one(idx: int, item: Any) -> dict[str, Any]:
            opp_dict = {
                "source": item.source,
                "post_type": item.post_type,
                "title": item.title,
                "company_or_client": item.company_or_client,
                "url": item.url,
                "location": item.location,
                "work_mode": item.work_mode,
                "salary_raw": item.salary_raw,
                "deadline": item.deadline,
                "raw_description": item.raw_description,
            }
            if use_llm_scoring and idx < 10:
                async with sem:
                    scored = await score_opportunity(opp_dict, profile=profile)
            else:
                scored = _deterministic_score(opp_dict, profile)
            opp_dict.update(scored)
            return opp_dict

        scored_items = await asyncio.gather(*[_score_one(i, it) for i, it in enumerate(new_items)])
        new_added = db.upsert_opportunities_batch(scored_items, user_id=user_id)

        db.log_scrape_finish(run_id, len(raw_items), new_added, "; ".join(warnings))
        return {
            "run_id": run_id,
            "total_found": len(raw_items),
            "new_added": new_added,
            "warnings": warnings,
        }
    except Exception as exc:
        db.log_scrape_finish(run_id, len(raw_items), 0, str(exc))
        raise


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = None
    if settings.scrape_interval_minutes > 0:
        async def _periodic() -> None:
            while True:
                await asyncio.sleep(settings.scrape_interval_minutes * 60)
                try:
                    await run_discovery_pipeline(include_public=True, browser_sources=[])
                except Exception:
                    pass

        task = asyncio.create_task(_periodic())
    yield
    if task:
        task.cancel()


app = FastAPI(title="Shabber Job & Freelance Agent", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "llm_configured": llm_client.is_configured(),
        "llm_provider": settings.llm_provider,
        "email_configured": is_email_configured(),
    }


@app.post("/api/auth/register")
def register_user(req: RegisterRequest, response: Response) -> dict[str, Any]:
    email = req.email.strip().lower()
    if "@" not in email or len(req.password) < 6:
        raise HTTPException(status_code=400, detail="Valid email and password (min 6 characters) are required.")
    if db.get_user_by_email(email):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    uid = db.create_user(email, hash_password(req.password), req.full_name)
    import copy
    blank = copy.deepcopy(BLANK_PROFILE_TEMPLATE)
    blank["email"] = email
    blank["name"] = (req.full_name or email.split("@")[0]).upper()
    prof_rec = db.save_profile(uid, blank, is_complete=False)
    _set_session_cookie(response, uid, email)
    return {
        "user": {"id": uid, "email": email, "full_name": req.full_name.strip(), "is_admin": False},
        "profile": prof_rec["profile"],
        "is_complete": prof_rec["is_complete"],
    }


@app.post("/api/auth/login")
def login_user(req: LoginRequest, response: Response) -> dict[str, Any]:
    email = req.email.strip().lower()
    user = db.get_user_by_email(email)
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    _set_session_cookie(response, int(user["id"]), user["email"])
    prof_rec = db.get_profile(int(user["id"]))
    return {
        "user": {
            "id": int(user["id"]),
            "email": user["email"],
            "full_name": user.get("full_name", ""),
            "is_admin": bool(user.get("is_admin", 0)),
        },
        "profile": (prof_rec or {}).get("profile") or get_active_profile(db, int(user["id"])),
        "is_complete": bool((prof_rec or {}).get("is_complete", False)),
    }


@app.post("/api/auth/logout")
def logout_user(response: Response) -> dict[str, str]:
    response.delete_cookie(SESSION_COOKIE, path="/")
    return {"status": "logged_out"}


@app.post("/api/auth/forgot-password")
def forgot_password(req: ForgotPasswordRequest) -> dict[str, Any]:
    import hashlib
    import secrets
    from datetime import datetime, timedelta, timezone

    email = req.email.strip().lower()
    user = db.get_user_by_email(email)
    if not user:
        return {"message": "If an account exists for that email, a 6-digit reset code has been issued.", "delivery": "none"}

    otp = str(secrets.randbelow(900000) + 100000)
    otp_hash = hashlib.sha256(otp.encode("utf-8")).hexdigest()
    expires = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
    db.create_password_reset(email, otp_hash, expires)

    if is_email_configured():
        try:
            send_password_reset_email(email, otp)
            return {"message": "A 6-digit reset code was sent to your email inbox.", "delivery": "email"}
        except Exception:
            pass

    return {
        "message": "Email delivery is blocked/unavailable on this server — use your one-time recovery code below.",
        "delivery": "fallback",
        "demo_otp": otp,
    }


@app.post("/api/auth/reset-password")
def reset_password(req: ResetPasswordRequest) -> dict[str, str]:
    import hashlib

    email = req.email.strip().lower()
    if len(req.new_password) < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters.")
    otp_hash = hashlib.sha256(req.otp.strip().encode("utf-8")).hexdigest()
    if not db.verify_and_consume_password_reset(email, otp_hash):
        raise HTTPException(status_code=400, detail="Invalid or expired reset code.")
    db.update_user_password(email, hash_password(req.new_password))
    return {"status": "password_reset", "message": "Password updated. You can now sign in."}


@app.get("/api/auth/me")
def get_me(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    prof_rec = db.get_profile(uid)
    return {
        "user": {
            "id": uid,
            "email": user["email"],
            "full_name": user.get("full_name", ""),
            "is_admin": bool(user.get("is_admin", 0)),
        },
        "profile": (prof_rec or {}).get("profile") or get_active_profile(db, uid),
        "is_complete": bool((prof_rec or {}).get("is_complete", False)),
        "llm_configured": llm_client.is_configured(),
    }


@app.get("/api/admin/users")
def admin_list_users(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    return {"users": db.list_users()}


@app.get("/api/profile")
def get_profile(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    prof_rec = db.get_profile(uid)
    return {
        "facts": get_active_profile(db, uid),
        "is_complete": bool((prof_rec or {}).get("is_complete", False)),
        "llm_configured": llm_client.is_configured(),
    }


@app.put("/api/profile")
def update_profile(req: ProfileUpdateRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    saved = db.save_profile(uid, req.profile, is_complete=req.is_complete)
    return {"facts": saved["profile"], "is_complete": saved["is_complete"]}


@app.post("/api/profiles/import-github")
async def import_github(req: GitHubImportRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    if not req.username.strip():
        raise HTTPException(status_code=400, detail="GitHub username is required.")
    try:
        return await import_github_profile(req.username.strip())
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"GitHub import failed: {exc}")


@app.get("/api/opportunities")
def list_opportunities(
    post_type: str | None = None,
    status: str | None = None,
    salary_label: str | None = None,
    min_score: int = 0,
    source: str | None = None,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    items = db.list_opportunities(
        post_type=post_type or None,
        status=status or None,
        salary_label=salary_label or None,
        min_score=min_score,
        source=source or None,
        user_id=int(user["id"]),
    )
    return {"items": items, "count": len(items)}


@app.post("/api/scrape")
async def trigger_scrape(req: ScrapeRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return await run_discovery_pipeline(
        include_public=req.include_public,
        browser_sources=req.browser_sources,
        user_id=int(user["id"]),
        use_llm_scoring=req.use_llm_scoring,
    )


@app.get("/api/scrape-runs")
def get_scrape_runs(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {"runs": db.list_scrape_runs(user_id=int(user["id"]))}


@app.post("/api/opportunities/{opp_id}/enrich")
async def enrich_opportunity(opp_id: int, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    opp = db.get_opportunity(opp_id, user_id=uid)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    details = await extract_full_job_details(opp)
    db.save_structured_details(opp_id, details, user_id=uid)
    return {"opportunity_id": opp_id, "structured_details": details}


class PrepareRequest(BaseModel):
    jd_full_match: bool = False


@app.post("/api/prepare/{opp_id}")
async def prepare_application(
    opp_id: int,
    req: PrepareRequest | None = None,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    uid = int(user["id"])
    opp = db.get_opportunity(opp_id, user_id=uid)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    profile = get_active_profile(db, uid)
    jd_full_match = bool(req.jd_full_match) if req else False
    result = await generate_tailored_pdf(opp, profile=profile, jd_full_match=jd_full_match)
    db.save_application_draft(
        opp_id=opp_id,
        resume_pdf_path=result["pdf_path"],
        cover_letter=result["cover_letter"],
        tailored_summary=result["tailored_summary"],
        user_id=uid,
    )
    return {
        "opportunity_id": opp_id,
        "pdf_filename": result["pdf_filename"],
        "pdf_url": f"/api/resumes/{result['pdf_filename']}",
        "cover_letter": result["cover_letter"],
        "tailored_summary": result["tailored_summary"],
    }


@app.get("/api/resumes/{filename}")
async def serve_resume_pdf(filename: str) -> FileResponse:
    safe_name = Path(filename).name
    pdf_path = settings.resumes_dir / safe_name
    if not pdf_path.exists():
        # Ephemeral cloud filesystems (e.g. Render) lose local PDFs on restart; regenerate on-the-fly from DB
        opp = None
        with db.connect() as conn:
            row = conn.execute(
                """
                SELECT o.*, a.resume_pdf_path, a.cover_letter, a.tailored_summary,
                       a.user_verified, a.applied_at, a.notes
                FROM opportunities o
                JOIN applications a ON o.id = a.opportunity_id
                WHERE a.resume_pdf_path LIKE ?
                LIMIT 1
                """,
                (f"%{safe_name}",),
            ).fetchone()
            if row:
                opp = db._deserialize_row(row)
        if not opp:
            import re as _re
            m = _re.search(r"_(\d+)\.pdf$", safe_name)
            if m:
                opp = db.get_opportunity(int(m.group(1)))
        if not opp:
            raise HTTPException(status_code=404, detail="Resume PDF not found")
        res = await generate_tailored_pdf(opp)
        pdf_path = Path(res["pdf_path"])
        db.save_application_draft(
            opp_id=opp["id"],
            resume_pdf_path=res["pdf_path"],
            cover_letter=opp.get("cover_letter") or res["cover_letter"],
            tailored_summary=res["tailored_summary"],
        )
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{pdf_path.name}"'},
    )


@app.post("/api/verify/{opp_id}")
def verify_application(opp_id: int, req: VerifyRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    opp = db.get_opportunity(opp_id, user_id=uid)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    if not opp.get("resume_pdf_path"):
        raise HTTPException(status_code=400, detail="Generate resume PDF before verifying.")
    db.verify_application(opp_id, cover_letter=req.cover_letter, notes=req.notes, user_id=uid)
    return {"status": "verified", "opportunity_id": opp_id}


@app.post("/api/apply/{opp_id}")
async def apply_guided(opp_id: int, background_tasks: BackgroundTasks, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    opp = db.get_opportunity(opp_id, user_id=uid)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    if not opp.get("user_verified"):
        raise HTTPException(
            status_code=400,
            detail="Resume & application must be verified by you before proceeding to apply.",
        )

    import os
    is_headless_cloud = bool(os.environ.get("RENDER")) or (os.name != "nt" and not os.environ.get("DISPLAY"))
    if is_headless_cloud:
        return {
            "status": "open_in_browser",
            "url": opp["url"],
            "message": "Verified! Opening the job application page in a new tab — upload your tailored PDF and submit.",
        }

    background_tasks.add_task(launch_guided_apply, opp)
    return {
        "status": "browser_launched",
        "url": opp["url"],
        "message": "Playwright browser opened with pre-filled details. Review, solve any CAPTCHA, and submit.",
    }


@app.post("/api/mark-applied/{opp_id}")
def mark_applied(opp_id: int, req: MarkAppliedRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    opp = db.get_opportunity(opp_id, user_id=uid)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    db.mark_applied(opp_id, notes=req.notes, user_id=uid)
    return {"status": "applied", "opportunity_id": opp_id}


@app.post("/api/skip/{opp_id}")
def skip_opportunity(opp_id: int, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    opp = db.get_opportunity(opp_id, user_id=uid)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    db.update_status(opp_id, "skipped", user_id=uid)
    return {"status": "skipped", "opportunity_id": opp_id}


@app.post("/api/auth/login-browser")
async def launch_login(req: LoginBrowserRequest, background_tasks: BackgroundTasks) -> dict[str, Any]:
    background_tasks.add_task(open_login_browser, req.url)
    return {
        "status": "launched",
        "message": "Persistent Chrome window opened. Sign in to LinkedIn/Naukri/Upwork and close the window when done.",
    }


@app.post("/api/notify-email")
def notify_email(req: NotifyEmailRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    items = db.list_opportunities(min_score=req.min_score, limit=req.limit, user_id=int(user["id"]))
    if not items:
        raise HTTPException(status_code=400, detail="No opportunities match the requested score.")
    try:
        return send_jobs_digest_email(items, to_email=req.to_email)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/opportunities/{opp_id}/email-recruiter")
def email_recruiter(opp_id: int, req: RecruiterEmailRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    opp = db.get_opportunity(opp_id, user_id=uid)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    if not opp.get("resume_pdf_path"):
        raise HTTPException(status_code=400, detail="Generate tailored Resume PDF first.")
    profile = get_active_profile(db, uid)
    cand_name = (profile.get("name") or "Candidate").title()
    subject = req.subject or f"Application for {opp['title']} — {cand_name}"
    body = req.body or opp.get("cover_letter") or "Please find attached my tailored resume."
    try:
        res = send_recruiter_application_email(
            to_email=req.to_email,
            subject=subject,
            body_text=body,
            pdf_path=opp["resume_pdf_path"],
        )
        db.verify_application(opp_id, cover_letter=body, notes=f"Emailed {req.to_email}", user_id=uid)
        db.mark_applied(opp_id, notes=f"Emailed {req.to_email}", user_id=uid)
        return res
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/chat/history")
def get_chat_history(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {"messages": db.get_chat_history(limit=50, user_id=int(user["id"]))}


@app.delete("/api/chat/history")
def clear_chat_history(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, str]:
    db.clear_chat_history(user_id=int(user["id"]))
    return {"status": "cleared"}


@app.post("/api/chat")
async def post_chat(req: ChatMessageRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    msg = req.message.strip()
    if not msg:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    return await handle_chat_message(db, msg, user_id=int(user["id"]))


@app.post("/api/chat/confirm/{action_id}")
def post_chat_confirm(action_id: int, req: ConfirmActionRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return confirm_pending_action(db, action_id, req.approve, user_id=int(user["id"]))


@app.get("/api/automation/settings")
def get_automation_settings(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return db.get_automation_permissions(user_id=int(user["id"]))


@app.put("/api/automation/settings")
def put_automation_settings(req: AutomationSettingsRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    updated = db.update_automation_permissions(req.model_dump(), user_id=uid)
    db.log_application_event("settings_updated", f"Updated automation level={updated['automation_level']}, daily_limit={updated['daily_limit'] or 'unlimited'}.", user_id=uid)
    return updated


@app.post("/api/automation/run")
async def trigger_automation_run(limit: int = 10, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return await run_application_pipeline(db, limit=limit, user_id=int(user["id"]))


@app.get("/api/automation/pending")
def get_pending_reviews(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {"items": db.list_pending_attempts(user_id=int(user["id"]))}


@app.post("/api/automation/pending/{attempt_id}/resolve")
def resolve_pending_review(attempt_id: int, req: ResolveAttemptRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    att = db.resolve_application_attempt(attempt_id, req.action, req.confirmation_text, user_id=uid)
    if not att:
        raise HTTPException(status_code=404, detail="Pending attempt not found.")
    if req.action == "submitted":
        try:
            res = verify_and_mark_applied(
                db,
                opp_id=int(att["opportunity_id"]),
                confirmation_text=req.confirmation_text,
                confirmation_url=req.confirmation_url,
                attempt_id=attempt_id,
            )
            schedule_followup(db, int(att["opportunity_id"]), days_ahead=5)
            return res
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    db.update_status(int(att["opportunity_id"]), "skipped", user_id=uid)
    db.log_application_event("attempt_skipped", f"Skipped attempt #{attempt_id}", opp_id=int(att["opportunity_id"]), user_id=uid)
    return {"ok": True, "status": "skipped"}


@app.get("/api/automation/history")
def get_application_history(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {"items": db.list_application_history(user_id=int(user["id"]))}


@app.get("/api/automation/events")
def get_automation_events(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {"items": db.list_application_events(user_id=int(user["id"]))}


@app.post("/api/automation/answer")
def post_answer_question(req: AnswerQuestionRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    opp = db.get_opportunity(req.opportunity_id, user_id=uid) if req.opportunity_id else None
    profile = get_active_profile(db, uid)
    res = generate_answer(req.question, opp, profile=profile)
    if req.opportunity_id and not res["needs_user_input"]:
        db.save_application_answer(req.opportunity_id, req.question, res["answer"], approved=True, user_id=uid)
    return res


@app.get("/api/interviews")
def get_interviews(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {"items": db.list_interviews(user_id=int(user["id"]))}


@app.post("/api/interviews")
def post_interview(req: InterviewCreateRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    iid = db.create_interview(
        company=req.company,
        role=req.role,
        scheduled_at=req.scheduled_at,
        round_name=req.round_name,
        prep_notes=req.prep_notes,
        opp_id=req.opportunity_id,
        user_id=uid,
    )
    db.log_application_event("interview_scheduled", f"Scheduled {req.round_name} with {req.company} ({req.role}).", opp_id=req.opportunity_id, user_id=uid)
    return {"id": iid, "status": "scheduled"}


@app.post("/api/interviews/{interview_id}/prep")
async def post_interview_prep(interview_id: int, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return await generate_interview_prep(db, interview_id, user_id=int(user["id"]))


@app.post("/api/automation/parse-form/{opp_id}")
async def post_parse_form(opp_id: int, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    uid = int(user["id"])
    opp = db.get_opportunity(opp_id, user_id=uid)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return await prepare_browser_application(db, opp)


@app.get("/api/followups")
def get_followups(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {"items": list_followups(db)}


@app.post("/api/followups/{opp_id}")
def post_schedule_followup(opp_id: int, days_ahead: int = 5, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    fid = schedule_followup(db, opp_id, days_ahead=days_ahead)
    return {"id": fid, "status": "scheduled"}


@app.get("/api/followups/draft/{opp_id}")
def get_followup_draft(opp_id: int, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, str]:
    opp = db.get_opportunity(opp_id, user_id=int(user["id"]))
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return draft_followup_message(opp)


class HRContactRequest(BaseModel):
    name: str
    role: str = ""
    company: str
    company_founded: int = 2005
    region: str = "Hyderabad"
    city: str = ""
    linkedin_url: str = ""
    email: str = ""
    connection_note: str = ""


class HRStatusRequest(BaseModel):
    status: str


@app.get("/api/hrs")
def list_hrs(
    region: str | None = None,
    search: str | None = None,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    uid = int(user["id"])
    if db.count_hr_contacts(user_id=uid) == 0:
        from app.hr_directory import get_seed_hr_contacts

        for item in get_seed_hr_contacts():
            db.create_hr_contact(item, user_id=uid)
    items = db.list_hr_contacts(user_id=uid, region=region, search=search)
    return {"items": items, "count": len(items)}


@app.post("/api/hrs")
def add_hr(req: HRContactRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    from app.hr_directory import _build_note, _li_search

    uid = int(user["id"])
    data = req.model_dump()
    if not data.get("linkedin_url"):
        data["linkedin_url"] = _li_search(f"{req.name} {req.company}")
    if not data.get("connection_note"):
        data["connection_note"] = _build_note(req.name, req.company, "Software & AI")
    hr_id = db.create_hr_contact(data, user_id=uid)
    return {"id": hr_id, "status": "created"}


@app.patch("/api/hrs/{hr_id}")
def patch_hr_status(hr_id: int, req: HRStatusRequest, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    allowed = {"not_contacted", "request_sent", "connected", "replied"}
    if req.status not in allowed:
        raise HTTPException(status_code=400, detail=f"Invalid status. Allowed: {sorted(allowed)}")
    ok = db.update_hr_status(hr_id, req.status, user_id=int(user["id"]))
    if not ok:
        raise HTTPException(status_code=404, detail="HR contact not found")
    return {"id": hr_id, "status": req.status}


frontend_dist = settings.base_dir / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
