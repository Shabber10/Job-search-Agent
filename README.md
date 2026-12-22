# CareerPilot AI — Autonomous Multi-User Job Portal & ATS Resume Agent

**Live Portal:** [https://shabber-job-portal.onrender.com](https://shabber-job-portal.onrender.com)

Multi-user job discovery, eligibility scoring, tailored 1-page ATS resume PDF generation, and autonomous application portal built with FastAPI, React, Playwright, and Supabase Postgres.

<!-- DEMO_START -->
## 🎬 Demo

![Demo](assets/demo.gif)

> [Watch HD Video (MP4)](assets/demo.mp4)
<!-- DEMO_END -->

## Features
- **Multi-Platform Discovery:**
  - Public feeds: RemoteOK, Remotive, Arbeitnow, Reddit (`r/forhire`, `r/IndiaDevelopers`).
  - Authenticated browser collectors (via persistent `./browser_profile/`): LinkedIn Jobs, LinkedIn Hiring Posts, Naukri, Internshala, Upwork.
- **Eligibility & Compensation Labeling:**
  - `Disclosed — meets target` (`≥ ₹6 LPA` full-time or `≥ ₹200/hr` part-time/freelance)
  - `Disclosed — secondary` (`₹5–6 LPA`)
  - `Disclosed — below target`
  - `Not disclosed — verify with recruiter`
- **Tailored 1-Page ATS Resume PDF + Cover Letter:** Generated strictly from verified facts in `about_me.md` / `app/profile_facts.py`.
- **Human-in-the-Loop Verification Gate:** Preview the PDF & edit the cover letter in the dashboard, then click **Verify PDF & Proceed to Apply** to launch Playwright with pre-filled details (pausing before final submission).

## Quick Start

1. Copy `.env.example` to `.env` and add your `GEMINI_API_KEY` and/or `OPENAI_API_KEY` (optional — works in rule-based mode without keys too):
   ```powershell
   Copy-Item .env.example .env
   ```
2. Start the app (serves both FastAPI backend + built React dashboard on `http://127.0.0.1:8000`):
   ```powershell
   .\start.ps1
   ```
   Or run backend + Vite dev server separately:
   ```powershell
   .\.venv\Scripts\uvicorn.exe app.main:app --reload
   cd frontend; npm run dev
   ```
3. Run tests:
   ```powershell
   .\.venv\Scripts\python.exe -m pytest -v
   ```
