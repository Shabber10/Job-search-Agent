"""Automated tests for salary classification, matcher rules, PDF generation, and API gating."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import Database
from app.main import app, db as app_db
from app.matcher import (
    SALARY_BELOW_TARGET,
    SALARY_MEETS_TARGET,
    SALARY_NOT_DISCLOSED,
    SALARY_SECONDARY,
    _deterministic_score,
    classify_salary,
)
from app.resume_builder import generate_tailored_pdf


def test_salary_classification():
    assert classify_salary("6 - 8 LPA") == SALARY_MEETS_TARGET
    assert classify_salary("5.5 LPA", "job", "Pune") == SALARY_SECONDARY
    assert classify_salary("3.5 LPA", "job", "Hyderabad") == SALARY_MEETS_TARGET
    assert classify_salary("4.2 LPA", "job", "Bengaluru") == SALARY_MEETS_TARGET
    assert classify_salary("4.2 LPA", "job", "Pune", "TCS") == SALARY_MEETS_TARGET
    assert classify_salary("3.5 LPA", "job", "Pune") == SALARY_BELOW_TARGET
    assert classify_salary("₹300/hr") == SALARY_MEETS_TARGET
    assert classify_salary("150/hr", "freelance") == SALARY_BELOW_TARGET
    assert classify_salary("Not disclosed") == SALARY_NOT_DISCLOSED
    assert classify_salary("") == SALARY_NOT_DISCLOSED


def test_matcher_fresher_vs_senior():
    fresher_job = {
        "title": "Junior Python Backend Developer",
        "raw_description": "2026 fresher welcome. Skills: Python, Flask, MySQL, React, Git.",
        "salary_raw": "6.5 LPA",
        "post_type": "job",
    }
    senior_job = {
        "title": "Senior Staff Architect",
        "raw_description": "Minimum 5+ years experience required.",
        "salary_raw": "20 LPA",
        "post_type": "job",
    }
    f_res = _deterministic_score(fresher_job)
    s_res = _deterministic_score(senior_job)
    assert f_res["match_score"] > s_res["match_score"]
    assert f_res["salary_label"] == SALARY_MEETS_TARGET


def test_generate_tailored_pdf(tmp_path: Path):
    opp = {
        "id": 9999,
        "title": "Python & AI Full-Stack Developer",
        "company_or_client": "TestCorp",
        "post_type": "job",
        "raw_description": "Looking for Python, Flask, React, and Gemini API integration.",
    }
    res = asyncio.run(generate_tailored_pdf(opp))
    pdf = Path(res["pdf_path"])
    assert pdf.exists()
    assert pdf.stat().st_size > 1000
    assert "AI-assisted test automation" in res["cover_letter"] or "ROPODS" in res["cover_letter"]


def test_api_verify_gate(tmp_path: Path):
    client = TestClient(app)
    opp_id, _ = app_db.upsert_opportunity(
        {
            "source": "TestSource",
            "post_type": "job",
            "title": "Python Flask Developer",
            "company_or_client": "Acme",
            "url": "https://example.com/job/test-gate-1",
            "match_score": 85,
        }
    )
    # Must reject apply before user verification
    resp = client.post(f"/api/apply/{opp_id}")
    assert resp.status_code == 400
    assert "verified" in resp.json()["detail"].lower()


def test_chat_endpoint_and_llm_routing():
    from app.llm_client import llm_client

    assert llm_client._provider_order("fast")[0] == "groq"
    assert llm_client._provider_order("pro")[0] == "gemini"

    client = TestClient(app)
    resp = client.post("/api/chat", json={"message": "Show Hyderabad jobs"})
    assert resp.status_code == 200
    data = resp.json()
    assert "reply" in data
    assert "action" in data


def test_phase1_eligibility_answers_and_verifier(tmp_path: Path):
    from app.answer_generator import generate_answer
    from app.application_eligibility import assess_application_readiness
    from app.application_verifier import verify_and_mark_applied
    from app.db import Database

    local_db = Database(db_path=tmp_path / "phase1.db")
    opp_id, _ = local_db.upsert_opportunity(
        {
            "source": "Codegnan LMS",
            "post_type": "job",
            "title": "Python Backend Developer",
            "company_or_client": "AcmeTech",
            "url": "https://example.com/jobs/acmetech-1",
            "location": "Hyderabad, Telangana",
            "salary_raw": "4.5 LPA",
            "match_score": 85,
            "eligibility_status": "Eligible (2026 B.Tech CSE)",
        }
    )
    opp = local_db.get_opportunity(opp_id)
    perms = local_db.get_automation_permissions()
    readiness = assess_application_readiness(opp, perms)
    assert readiness["eligible"] is True

    ans = generate_answer("What is your graduation year and CGPA?", opp)
    assert ans["needs_user_input"] is False
    assert "2026" in ans["answer"]

    unk = generate_answer("Describe your preferred work culture in 3 words.", opp)
    assert unk["needs_user_input"] is True

    try:
        verify_and_mark_applied(local_db, opp_id, "", "")
        assert False, "Should have raised ValueError without confirmation"
    except ValueError:
        pass

    ev = verify_and_mark_applied(local_db, opp_id, "Confirmation #ACME-123")
    assert ev["ok"] is True
    assert local_db.get_opportunity(opp_id)["status"] == "applied"


def test_followup_and_interview_prep(tmp_path: Path):
    from app.db import Database
    from app.followup_manager import draft_followup_message, list_followups, schedule_followup
    from app.interview_manager import generate_interview_prep

    local_db = Database(db_path=tmp_path / "phase45.db")
    opp_id, _ = local_db.upsert_opportunity(
        {
            "source": "Codegnan LMS",
            "post_type": "job",
            "title": "Full Stack Developer",
            "company_or_client": "BetaLabs",
            "url": "https://example.com/jobs/betalabs",
            "match_score": 88,
        }
    )
    fid = schedule_followup(local_db, opp_id, days_ahead=5)
    assert fid > 0
    assert len(list_followups(local_db)) == 1
    draft = draft_followup_message(local_db.get_opportunity(opp_id))
    assert "BetaLabs" in draft["body"]

    iv_id = local_db.create_interview("BetaLabs", "Full Stack Developer", "15 Dec, 11:00 AM", opp_id=opp_id)
    prep = asyncio.run(generate_interview_prep(local_db, iv_id))
    assert prep["ok"] is True
    assert len(prep["prep_notes"]) > 30
