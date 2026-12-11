"""FastAPI backend + background scheduler for Shabber's Job & Freelance Agent."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.applier import launch_guided_apply
from app.chat_agent import confirm_pending_action, handle_chat_message
from app.config import settings
from app.db import Database
from app.job_details import extract_full_job_details
from app.llm_client import llm_client
from app.matcher import score_opportunity
from app.notifier import is_email_configured, send_jobs_digest_email, send_recruiter_application_email
from app.profile_facts import CANDIDATE_FACTS
from app.resume_builder import generate_tailored_pdf
from app.scrapers.browser_collectors import collect_browser_sources, open_login_browser
from app.scrapers.public_boards import collect_all_public

db = Database()


class ScrapeRequest(BaseModel):
    include_public: bool = True
    browser_sources: list[str] = []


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


async def run_discovery_pipeline(
    include_public: bool = True, browser_sources: list[str] | None = None
) -> dict[str, Any]:
    sources_used: list[str] = []
    if include_public:
        sources_used.extend(["RemoteOK", "Remotive", "Arbeitnow", "Reddit"])
    if browser_sources:
        sources_used.extend(browser_sources)

    run_id = db.log_scrape_start(sources_used)
    warnings: list[str] = []
    raw_items = []

    try:
        if include_public:
            raw_items.extend(await collect_all_public())
        if browser_sources:
            b_items, b_warnings = await collect_browser_sources(browser_sources)
            raw_items.extend(b_items)
            warnings.extend(b_warnings)

        new_added = 0
        for item in raw_items:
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
            scored = await score_opportunity(opp_dict)
            opp_dict.update(scored)
            _, is_new = db.upsert_opportunity(opp_dict)
            if is_new:
                new_added += 1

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


@app.get("/api/profile")
def get_profile() -> dict[str, Any]:
    return {"facts": CANDIDATE_FACTS, "llm_configured": llm_client.is_configured()}


@app.get("/api/opportunities")
def list_opportunities(
    post_type: str | None = None,
    status: str | None = None,
    salary_label: str | None = None,
    min_score: int = 0,
    source: str | None = None,
) -> dict[str, Any]:
    items = db.list_opportunities(
        post_type=post_type or None,
        status=status or None,
        salary_label=salary_label or None,
        min_score=min_score,
        source=source or None,
    )
    return {"items": items, "count": len(items)}


@app.post("/api/scrape")
async def trigger_scrape(req: ScrapeRequest) -> dict[str, Any]:
    return await run_discovery_pipeline(
        include_public=req.include_public,
        browser_sources=req.browser_sources,
    )


@app.get("/api/scrape-runs")
def get_scrape_runs() -> dict[str, Any]:
    return {"runs": db.list_scrape_runs()}


@app.post("/api/opportunities/{opp_id}/enrich")
async def enrich_opportunity(opp_id: int) -> dict[str, Any]:
    opp = db.get_opportunity(opp_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    details = await extract_full_job_details(opp)
    db.save_structured_details(opp_id, details)
    return {"opportunity_id": opp_id, "structured_details": details}


@app.post("/api/prepare/{opp_id}")
async def prepare_application(opp_id: int) -> dict[str, Any]:
    opp = db.get_opportunity(opp_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    result = await generate_tailored_pdf(opp)
    db.save_application_draft(
        opp_id=opp_id,
        resume_pdf_path=result["pdf_path"],
        cover_letter=result["cover_letter"],
        tailored_summary=result["tailored_summary"],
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
def verify_application(opp_id: int, req: VerifyRequest) -> dict[str, Any]:
    opp = db.get_opportunity(opp_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    if not opp.get("resume_pdf_path"):
        raise HTTPException(status_code=400, detail="Generate resume PDF before verifying.")
    db.verify_application(opp_id, cover_letter=req.cover_letter, notes=req.notes)
    return {"status": "verified", "opportunity_id": opp_id}


@app.post("/api/apply/{opp_id}")
async def apply_guided(opp_id: int, background_tasks: BackgroundTasks) -> dict[str, Any]:
    opp = db.get_opportunity(opp_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    if not opp.get("user_verified"):
        raise HTTPException(
            status_code=400,
            detail="Resume & application must be verified by you before proceeding to apply.",
        )

    background_tasks.add_task(launch_guided_apply, opp)
    return {
        "status": "browser_launched",
        "message": "Playwright browser opened with pre-filled details. Review, solve any CAPTCHA, and submit.",
    }


@app.post("/api/mark-applied/{opp_id}")
def mark_applied(opp_id: int, req: MarkAppliedRequest) -> dict[str, Any]:
    opp = db.get_opportunity(opp_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    db.mark_applied(opp_id, notes=req.notes)
    return {"status": "applied", "opportunity_id": opp_id}


@app.post("/api/skip/{opp_id}")
def skip_opportunity(opp_id: int) -> dict[str, Any]:
    opp = db.get_opportunity(opp_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    db.update_status(opp_id, "skipped")
    return {"status": "skipped", "opportunity_id": opp_id}


@app.post("/api/auth/login-browser")
async def launch_login(req: LoginBrowserRequest, background_tasks: BackgroundTasks) -> dict[str, Any]:
    background_tasks.add_task(open_login_browser, req.url)
    return {
        "status": "launched",
        "message": "Persistent Chrome window opened. Sign in to LinkedIn/Naukri/Upwork and close the window when done.",
    }


@app.post("/api/notify-email")
def notify_email(req: NotifyEmailRequest) -> dict[str, Any]:
    items = db.list_opportunities(min_score=req.min_score, limit=req.limit)
    if not items:
        raise HTTPException(status_code=400, detail="No opportunities match the requested score.")
    try:
        return send_jobs_digest_email(items, to_email=req.to_email)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/opportunities/{opp_id}/email-recruiter")
def email_recruiter(opp_id: int, req: RecruiterEmailRequest) -> dict[str, Any]:
    opp = db.get_opportunity(opp_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    if not opp.get("resume_pdf_path"):
        raise HTTPException(status_code=400, detail="Generate tailored Resume PDF first.")
    subject = req.subject or f"Application for {opp['title']} — Shabber Hussain"
    body = req.body or opp.get("cover_letter") or "Please find attached my tailored resume."
    try:
        res = send_recruiter_application_email(
            to_email=req.to_email,
            subject=subject,
            body_text=body,
            pdf_path=opp["resume_pdf_path"],
        )
        db.verify_application(opp_id, cover_letter=body, notes=f"Emailed {req.to_email}")
        db.mark_applied(opp_id, notes=f"Emailed {req.to_email}")
        return res
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/chat/history")
def get_chat_history() -> dict[str, Any]:
    return {"messages": db.get_chat_history(limit=50)}


@app.delete("/api/chat/history")
def clear_chat_history() -> dict[str, str]:
    db.clear_chat_history()
    return {"status": "cleared"}


@app.post("/api/chat")
async def post_chat(req: ChatMessageRequest) -> dict[str, Any]:
    msg = req.message.strip()
    if not msg:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    return await handle_chat_message(db, msg)


@app.post("/api/chat/confirm/{action_id}")
def post_chat_confirm(action_id: int, req: ConfirmActionRequest) -> dict[str, Any]:
    return confirm_pending_action(db, action_id, req.approve)


frontend_dist = settings.base_dir / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
