"""Tailored 1-page ATS Resume PDF and cover letter/proposal generator."""

from __future__ import annotations

import copy
import re
from typing import Any

from jinja2 import Environment, FileSystemLoader

from app.config import settings
from app.llm_client import llm_client
from app.profile_facts import CANDIDATE_FACTS


def _slug(text: str, max_len: int = 32) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", (text or "").strip()).strip("_")
    return cleaned[:max_len] or "Role"


_MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def _project_sort_key(proj: dict[str, Any]) -> tuple[int, int]:
    """Return (year, month) of the latest date in proj['date'] so latest projects sort first."""
    date_str = (proj.get("date") or "").lower()
    matches = re.findall(r"([a-z]+)\s+(20\d{2})", date_str)
    if matches:
        mon_str, yr_str = matches[-1]
        return (int(yr_str), _MONTH_MAP.get(mon_str, 0))
    yr_match = re.findall(r"(20\d{2})", date_str)
    return (int(yr_match[-1]) if yr_match else 0, 0)


def _select_projects(opp: dict[str, Any], limit: int = 2, profile: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    prof = profile or CANDIDATE_FACTS
    text = f"{opp.get('title', '')} {opp.get('raw_description', '')}".lower()
    scored: list[tuple[int, tuple[int, int], dict[str, Any]]] = []
    for proj in prof.get("projects") or []:
        score = sum(2 for tag in (proj.get("tags") or []) if tag in text)
        if any(w in text for w in (proj.get("stack") or "").lower().split(", ") if w):
            score += 1
        scored.append((score, _project_sort_key(proj), proj))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    chosen = [copy.deepcopy(p) for _, _, p in scored[:limit]]
    chosen.sort(key=_project_sort_key, reverse=True)
    return chosen


def _skill_tokens(skill: str) -> list[str]:
    stop = {"api", "apis", "js", "css", "ui", "ux", "framework", "tools"}
    tokens = [t for t in re.split(r"[\s/().]+", skill.lower()) if len(t) > 1 and t not in stop]
    return tokens or [skill.lower().strip()]


def _prioritize_skills(
    opp: dict[str, Any],
    selected_projects: list[dict[str, Any]] | None = None,
    internship_bullets: list[str] | None = None,
    profile: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Keep only role-relevant or project/internship-backed verified skills, ordered by JD match with zero duplicates."""
    prof = profile or CANDIDATE_FACTS
    jd = f"{opp.get('title', '')} {opp.get('raw_description', '')}".lower()
    intern = prof.get("internship") or {}
    proof_parts: list[str] = list(internship_bullets if internship_bullets is not None else (intern.get("bullets") or []))
    for p in (selected_projects if selected_projects is not None else (prof.get("projects") or [])):
        proof_parts.append(p.get("stack", ""))
        proof_parts.extend(p.get("bullets") or [])
    proof_text = " ".join(proof_parts).lower()

    base = prof.get("skills") or {}
    tailored: dict[str, str] = {}
    seen_global: set[str] = set()
    for cat, csv_str in base.items():
        items = [s.strip() for s in str(csv_str or "").split(",") if s.strip() and s.strip().lower() not in seen_global]
        matched = [s for s in items if any(re.search(rf"\b{re.escape(tok)}\b", jd) for tok in _skill_tokens(s))]
        backed = [
            s for s in items
            if s not in matched and any(re.search(rf"\b{re.escape(tok)}\b", proof_text) for tok in _skill_tokens(s))
        ]
        ordered = matched + backed
        if not ordered and items:
            ordered = items[:2]
        seen_global.update(s.lower() for s in ordered)
        tailored[cat] = ", ".join(ordered)
    return tailored


def _select_certifications(opp: dict[str, Any], profile: dict[str, Any] | None = None) -> str:
    """Filter certifications to only those relevant to the target role (omit unrelated Java/Security certs unless matched)."""
    prof = profile or CANDIDATE_FACTS
    jd = f"{opp.get('title', '')} {opp.get('raw_description', '')}".lower()
    tagged = prof.get("certifications_tagged") or []
    if not tagged:
        return str(prof.get("certifications") or "")
    chosen: list[str] = []
    for cert in tagged:
        tags = cert.get("tags", [])
        if "java" in tags and not re.search(r"\b(java|spring|jdbc)\b", jd):
            continue
        if "security" in tags and not re.search(r"\b(security|cyber|infosec|pentest|soc)\b", jd):
            continue
        chosen.append(cert["name"])
    return ", ".join(chosen) if chosen else str(prof.get("certifications") or "")


def _order_skill_rows(opp: dict[str, Any], skills: dict[str, str]) -> list[tuple[str, str]]:
    """Order skill categories by role track and merge sparse 1-2 item categories (e.g. Databases into Backend)."""
    jd = f"{opp.get('title', '')} {opp.get('raw_description', '')}".lower()
    work = dict(skills)
    labels = {
        "languages": "Programming Languages",
        "frontend": "Frontend",
        "backend": "Backend & APIs",
        "databases": "Databases",
        "ai_automation": "AI & Automation",
        "tools": "Tools & Platforms",
    }
    db_items = [x.strip() for x in (work.get("databases") or "").split(",") if x.strip()]
    if 0 < len(db_items) <= 2 and work.get("backend"):
        work["backend"] = f"{work['backend']}, {', '.join(db_items)}"
        work["databases"] = ""
        labels["backend"] = "Backend & Databases"

    if re.search(r"\b(ai|genai|llm|rag|ml|forward deployed|artificial intelligence|machine learning)\b", jd):
        order = ["ai_automation", "languages", "backend", "databases", "frontend", "tools"]
    elif re.search(r"\b(python|backend|django|flask|fastapi|analyst)\b", jd) and not re.search(
        r"\b(full stack|fullstack|react|frontend)\b", jd
    ):
        order = ["languages", "backend", "databases", "ai_automation", "tools", "frontend"]
    else:
        order = ["languages", "frontend", "backend", "databases", "ai_automation", "tools"]
    return [(labels[k], work[k]) for k in order if work.get(k)]


def _default_tailoring(opp: dict[str, Any], profile: dict[str, Any] | None = None) -> dict[str, Any]:
    prof = profile or CANDIDATE_FACTS
    title = opp.get("title") or "Software Developer"
    company = opp.get("company_or_client") or "your team"
    jd = f"{title} {opp.get('raw_description', '')}".lower()
    is_freelance = opp.get("post_type") in ("freelance", "social_post")
    custom_intern_bullets = list((prof.get("internship") or {}).get("bullets") or [])
    is_ropods = "ropods" in str((prof.get("internship") or {}).get("company") or "").lower()

    if re.search(r"\b(ai|genai|llm|rag|ml|forward deployed|artificial intelligence|machine learning)\b", jd):
        focus_phrase = "AI-integrated applications, Gemini/LLM APIs, and Python backend services"
        objective = (
            f"Computer Science graduate with practical experience in Python, Generative AI, and LLM-based application development. "
            f"Seeking an entry-level {title} role at {company} to contribute to intelligent software workflows and reliable AI solutions."
        )
        internship_bullets = [
            "Engineered AI-assisted Python and Pytest test generation pipelines using Gemini, Claude, and Antigravity, cutting manual QA test-case, scenario, and validation dataset preparation time by ~90%.",
            "Executed automated validation scripts on Android applications using Appium, personally diagnosing script failures, inspecting device logs, debugging element locators, and verifying expected outputs across test runs.",
            "Maintained reproducible QA regression suites and structured validation runs across mobile and web builds using Git and GitHub pull requests with clean, traceable commit history.",
        ] if is_ropods else custom_intern_bullets
    elif re.search(r"\b(react|frontend)\b", jd) and not re.search(r"\b(full stack|fullstack)\b", jd):
        focus_phrase = "responsive frontend development using React.js, JavaScript, TypeScript, and Tailwind CSS"
        objective = (
            f"Computer Science graduate with hands-on experience in React.js, JavaScript, HTML5, and CSS3 interface development. "
            f"Seeking an entry-level {title} position at {company} to build reusable UI components and responsive web applications."
        )
        internship_bullets = [
            "Engineered Python and Pytest automated test suites supported by Gemini, Claude, and Antigravity, reducing manual test-case and validation data preparation time by ~90% across web and mobile builds.",
            "Executed automated test runs via Appium on Android builds, debugging API and UI integration issues, inspecting device logs, resolving selector flakiness, and verifying expected application outputs.",
            "Maintained reproducible QA regression suites and structured validation runs across mobile and web builds using Git and GitHub pull requests with clean, traceable commit history.",
        ] if is_ropods else custom_intern_bullets
    elif re.search(r"\b(full stack|fullstack|node)\b", jd):
        focus_phrase = "full-stack web applications using React.js, Node.js/Express, Python/Flask, and SQL databases"
        objective = (
            f"Computer Science graduate with hands-on experience building web applications using React.js, Node.js, Express.js, and SQL. "
            f"Seeking an entry-level {title} role at {company} to contribute to scalable applications and reliable user-focused solutions."
        )
        internship_bullets = [
            "Engineered Python and Pytest automated test suites supported by Gemini, Claude, and Antigravity, reducing manual test-case and validation data preparation time by ~90% across web and mobile builds.",
            "Executed automated test runs via Appium on Android builds, debugging API and UI integration issues, inspecting device logs, resolving selector flakiness, and verifying expected application outputs.",
            "Maintained reproducible QA regression suites and structured validation runs across mobile and web builds using Git and GitHub pull requests with clean, traceable commit history.",
        ] if is_ropods else custom_intern_bullets
    else:
        focus_phrase = "Python backend development, REST APIs, relational databases, and automated testing"
        objective = (
            f"Computer Science graduate with practical knowledge of Python, Flask, REST APIs, and SQL backend development. "
            f"Seeking an entry-level {title} position at {company} to build reliable backend services and contribute to production software."
        )
        internship_bullets = list((profile or CANDIDATE_FACTS).get("internship", {}).get("bullets") or [])

    prof = profile or CANDIDATE_FACTS
    cand_name = (prof.get("name") or "Candidate").title()
    gh = prof.get("github", "")
    pf = prof.get("portfolio", "")
    em = prof.get("email", "")
    ph = prof.get("phone", "")
    proj_names = ", ".join(p.get("name", "").split("–")[0].strip() for p in (prof.get("projects") or [])[:3] if p.get("name"))

    intern = prof.get("internship") or {}
    intern_clause = (
        f" and recent {intern.get('role', 'Intern')} at {intern.get('company')}"
        if intern.get("company")
        else ""
    )
    if is_freelance:
        cover_letter = (
            f"Hi {company},\n\n"
            f"I saw your post for \"{title}\" and would love to help deliver this.\n\n"
            f"I'm {cand_name}{intern_clause}, with hands-on experience building and deploying software applications"
            + (f" (including {proj_names})" if proj_names else "")
            + ".\n\n"
            f"GitHub: {gh} | Portfolio: {pf}\n\n"
            f"Best regards,\n{cand_name}\n"
            f"{em} | {ph}"
        )
    else:
        cover_letter = (
            f"Dear Hiring Team at {company},\n\n"
            f"I am writing to apply for the {title} role. With my background{intern_clause}, I bring practical experience in {focus_phrase}.\n\n"
            + (f"I have built and deployed end-to-end applications including {proj_names}.\n\n" if proj_names else "")
            + f"Portfolio: {pf} | GitHub: {gh}\n\n"
            f"Sincerely,\n{cand_name}\n"
            f"{em} | {ph}"
        )

    return {
        "objective": objective,
        "skills": _prioritize_skills(opp, profile=prof),
        "internship_bullets": internship_bullets,
        "project_bullets": {},
        "cover_letter": cover_letter,
    }


def _apply_jd_full_match_skills(opp: dict[str, Any], skills: dict[str, str]) -> dict[str, str]:
    """Ensure every required JD skill/keyword appears in Technical Skills when JD Full-Match mode is enabled."""
    req = [str(s).strip() for s in (opp.get("required_skills") or []) if str(s).strip()]
    jd = f"{opp.get('title', '')} {opp.get('raw_description', '')}".lower()
    extra_map = [
        ("dsa", "languages", "DSA"),
        ("python", "languages", "Python"),
        ("javascript", "languages", "JavaScript"),
        ("typescript", "languages", "TypeScript"),
        ("react", "frontend", "React.js"),
        ("angular", "frontend", "Angular"),
        ("capacitor", "frontend", "Capacitor"),
        ("node", "backend", "Node.js"),
        ("express", "backend", "Express.js"),
        ("mongodb", "databases", "MongoDB"),
        ("mysql", "databases", "MySQL"),
        ("postgresql", "databases", "PostgreSQL"),
        ("sql", "databases", "SQL"),
        ("aws", "tools", "AWS"),
        ("firebase", "tools", "Firebase"),
        ("git", "tools", "Git"),
    ]
    merged = dict(skills)
    existing_all = ", ".join(merged.values()).lower()
    for kw, cat, label in extra_map:
        if (re.search(rf"\b{re.escape(kw)}\b", jd) or any(kw in r.lower() for r in req)) and kw not in existing_all:
            cur = [x.strip() for x in (merged.get(cat) or "").split(",") if x.strip()]
            cur.insert(0, label)
            merged[cat] = ", ".join(cur)
            existing_all += f", {label.lower()}"
    return merged


async def render_resume_html(
    opp: dict[str, Any], profile: dict[str, Any] | None = None, jd_full_match: bool = False
) -> tuple[str, dict[str, Any]]:
    """Generate a job-tailored resume HTML and cover letter (strict verified facts by default, or JD Full-Match for Codegnan ATS)."""
    prof = profile or CANDIDATE_FACTS
    tailoring = _default_tailoring(opp, profile=prof)
    selected_projects = _select_projects(opp, limit=3, profile=prof)
    tailoring["skills"] = _prioritize_skills(opp, selected_projects, tailoring["internship_bullets"], profile=prof)
    if jd_full_match:
        tailoring["skills"] = _apply_jd_full_match_skills(opp, tailoring["skills"])

    if llm_client.is_configured():
        proj_context = "\n".join(
            f"- {p['id']} ({p['name']} | Stack: {p['stack']}): {' '.join(p['bullets'])}"
            for p in selected_projects
        )
        jd_mode_rule = (
            "- CODEGNAN JD FULL-MATCH MODE ENABLED: Naturally incorporate ALL required and secondary skills from the Target Job Description across the Summary, Technical Skills, Internship bullets, and Project bullets so the resume passes strict keyword/ATS checks (include DSA, Node.js, React.js, MongoDB, and other JD skills if listed in Target Job), while keeping bullets grounded in the candidate's projects and 1-page layout."
            if jd_full_match
            else "- Use ONLY verified facts: 2026 B.Tech CSE (Parul University, CGPA 7.26, no backlogs); AI Automation Intern at ROPODS (Jan-Apr 2026, AI-assisted Python/Pytest/Appium test generation cutting manual test-prep time by ~90%, plus Android Appium debugging); Codegnan Hackathon Winner Team Lead (KisanDirect); Skills: Python, JavaScript, TypeScript, SQL, DSA, HTML5, CSS3, React.js, Next.js, Vite, Tailwind, React Native, Flask, Node.js, Express.js, FastAPI, Django, REST APIs, MySQL, PostgreSQL, SQLite, SQLAlchemy, Supabase, Generative AI/LLMs (Gemini, OpenAI), Pytest, Appium, Selenium, LangChain/RAG, Git, GitHub."
        )
        prompt = f"""Tailor ALL key sections of Shabber Hussain's 1-page ATS resume specifically for this target job.
STRICT TRUTHFULNESS & ATS RULES:
{jd_mode_rule}
- INCLUDE THE ROPODS ~90% METRIC: In internship_bullets bullet 1, explicitly mention cutting manual QA test-preparation time by ~90% via AI-assisted test generation.
- NEVER invent unconfirmed metrics (like user counts) or expose private Live Fix code, and NEVER claim unbacked domain experience in the objective (e.g. do not claim "advertising operations" unless backed by a project).
- NEVER use first-person pronouns ("I", "me", "my") in objective or bullets.
- CAREER OBJECTIVE RULE (CRITICAL): Write "objective" as ONE short paragraph of 2 to 3 complete lines (35 to 55 words, ~220 to 325 characters) following: Target Role + Technical Skills (2-4 relevant verified skills) + Practical Ability + Contribution. Be honest about entry-level experience; avoid generic phrases ("challenging position", "reputed company", "grow my career"), never list every language, and never stuff ATS keywords artificially.
- STRICT BULLET COUNT RULE (CRITICAL):
  * "internship_bullets" MUST have 3 or 4 bullets (min 3, max 4).
  * Each project in "project_bullets" MUST have 3 or 4 bullets (min 3, max 4 — never 2).
- STRICT BULLET LENGTH & 6-7 LINE ENTRY RULE (CRITICAL):
  * Default EVERY bullet to 2 FULL LINES: 215 to 238 characters (~30-35 words), so 3 bullets = 6 lines total per entry.
  * If any bullet is 1 full line (108 to 122 chars), include a 4th bullet so every Internship and Project entry totals 6 lines (7 lines max).
  * NEVER exceed 2 lines per bullet and NEVER write half-filled lines between 123 and 212 characters.
- NATURAL VARIED WORDING & ZERO REPEATED ACTION KEYWORDS (CRITICAL): Vary sentence structure and endings naturally across every bullet (avoid repetitive endings like "workflows reliably" or "seamlessly", and NEVER use generic buzzwords like "robust", "seamless", "dynamic", "cutting-edge", or "synergy"). Never claim domain experience (such as "LMS") unless it appears in the candidate's own projects. Across ALL bullets in the entire resume (Internship + Projects), action keywords (built, implemented, integrated, developed, designed, engineered, automated, created, deployed, constructed, orchestrated, streamlined, delivered, validated) may appear AT MOST ONCE anywhere in the bullets.
- COMPANY & ROLE-SPECIFIC FRAMING: Rewrite the Career Objective, Internship bullets, and ALL 3 Projects' bullets specifically for {opp.get('company_or_client')}'s {opp.get('title')} role and JD terminology (never reuse generic phrasing across different companies).
- Tailor "skills" by keeping ONLY skills relevant to the target role AND backed by the Internship/selected projects (no unused buzzwords), putting JD-matching skills FIRST in each category.
- Reframe "internship_bullets" (3-4 bullets) and "project_bullets" (3-4 bullets per project) to mirror the JD's terminology.

Target Job:
Title: {opp.get('title')}
Company: {opp.get('company_or_client')}
Description: {(opp.get('raw_description') or '')[:2200]}

Selected Projects to reframe:
{proj_context}

Return JSON with exact keys:
{{
  "objective": "2-3 complete lines (35-55 words, 220-325 chars): Target Role + 2-4 relevant skills + practical ability + contribution",
  "skills": {{
    "languages": "comma-separated languages with JD matches first",
    "frontend": "comma-separated frontend skills with JD matches first",
    "backend": "comma-separated backend skills with JD matches first",
    "databases": "comma-separated DB skills with JD matches first",
    "ai_automation": "comma-separated AI/testing skills with JD matches first",
    "tools": "comma-separated tools"
  }},
  "internship_bullets": ["bullet 1", "bullet 2", "bullet 3"],
  "project_bullets": {{
    "{selected_projects[0]['id']}": ["bullet 1", "bullet 2", "bullet 3"],
    "{selected_projects[1]['id'] if len(selected_projects) > 1 else 'p2'}": ["bullet 1", "bullet 2", "bullet 3"],
    "{selected_projects[2]['id'] if len(selected_projects) > 2 else 'p3'}": ["bullet 1", "bullet 2", "bullet 3"]
  }},
  "cover_letter": "concise tailored cover letter or freelance proposal (mention ROPODS internship for full-time jobs)"
}}"""
        llm_res = await llm_client.complete_json(prompt, tier="pro")
        if llm_res and llm_res.get("objective") and llm_res.get("cover_letter"):
            obj_text = str(llm_res["objective"]).strip()
            if 205 <= len(obj_text) <= 345:
                tailoring["objective"] = obj_text
            cl_text = str(llm_res["cover_letter"])
            if opp.get("post_type") in ("freelance", "social_post") or "ROPODS" in cl_text or "AI-assisted test automation" in cl_text:
                tailoring["cover_letter"] = cl_text
            if isinstance(llm_res.get("skills"), dict):
                # Enforce strict whitelist: only allow verified skills from profile
                allowed = {
                    s.strip().lower(): s.strip()
                    for v in (prof.get("skills") or {}).values()
                    for s in str(v or "").split(",")
                    if s.strip()
                }
                # Filter to only JD-relevant or project/internship-backed skills (zero unused buzzwords)
                backed_map = _prioritize_skills(opp, selected_projects, tailoring["internship_bullets"], profile=prof)
                for k, backed_csv in backed_map.items():
                    backed_set = {x.strip().lower() for x in backed_csv.split(",") if x.strip()}
                    if llm_res["skills"].get(k):
                        proposed = [x.strip() for x in str(llm_res["skills"][k]).split(",") if x.strip()]
                        filtered = [x for x in proposed if x.lower() in allowed and x.lower() in backed_set]
                        for b in [s.strip() for s in backed_csv.split(",") if s.strip()]:
                            if b.lower() not in {f.lower() for f in filtered}:
                                filtered.append(b)
                        tailoring["skills"][k] = ", ".join(filtered)
                    else:
                        tailoring["skills"][k] = backed_csv
                # Ensure zero cross-category duplicates after LLM reordering
                seen_skills: set[str] = set()
                for k in (prof.get("skills") or {}):
                    deduped = []
                    for item in [x.strip() for x in tailoring["skills"].get(k, "").split(",") if x.strip()]:
                        if item.lower() not in seen_skills:
                            seen_skills.add(item.lower())
                            deduped.append(item)
                    tailoring["skills"][k] = ", ".join(deduped)
            if isinstance(llm_res.get("internship_bullets"), list) and llm_res["internship_bullets"]:
                clean_int = []
                for idx, b in enumerate(llm_res["internship_bullets"][:4]):
                    bs = str(b).strip()
                    if (123 <= len(bs) <= 212 or len(bs) > 245) and idx < len(tailoring["internship_bullets"]):
                        clean_int.append(tailoring["internship_bullets"][idx])
                    else:
                        clean_int.append(bs)
                if len(clean_int) >= 3:
                    tailoring["internship_bullets"] = clean_int
            if isinstance(llm_res.get("project_bullets"), dict):
                for proj in selected_projects:
                    custom_bullets = llm_res["project_bullets"].get(proj["id"])
                    if isinstance(custom_bullets, list) and custom_bullets:
                        clean_pb = []
                        for idx, b in enumerate(custom_bullets[:4]):
                            bs = str(b).strip()
                            if (123 <= len(bs) <= 212 or len(bs) > 245) and idx < len(proj["bullets"]):
                                clean_pb.append(proj["bullets"][idx])
                            else:
                                clean_pb.append(bs)
                        while len(clean_pb) < 3 and len(proj["bullets"]) > len(clean_pb):
                            clean_pb.append(proj["bullets"][len(clean_pb)])
                        proj["bullets"] = clean_pb[:4]

    # Deduplicate opening action verbs AND repeated action keywords across ALL bullets
    alt_verbs = [
        "Architected", "Engineered", "Developed", "Automated", "Orchestrated",
        "Constructed", "Streamlined", "Delivered", "Validated", "Configured",
        "Designed", "Refactored", "Accelerated", "Established", "Spearheaded",
        "Assembled", "Formulated", "Produced", "Crafted", "Enforced",
        "Coordinated", "Structured", "Executed", "Maintained", "Connected",
        "Paired", "Published", "Embedded", "Implemented", "Integrated",
    ]
    action_synonyms = {
        "built": ["crafted", "assembled", "constructed", "produced"],
        "implemented": ["established", "enforced", "configured", "structured"],
        "integrated": ["connected", "paired", "linked", "embedded"],
        "developed": ["engineered", "created", "formulated", "designed"],
        "designed": ["shaped", "architected", "structured", "crafted"],
        "created": ["produced", "authored", "formulated", "assembled"],
        "deployed": ["published", "hosted", "shipped", "launched"],
        "automated": ["streamlined", "scripted", "scheduled", "accelerated"],
        "validated": ["verified", "audited", "tested", "checked"],
        "streamlined": ["accelerated", "optimized", "simplified", "expedited"],
    }
    used_verbs: set[str] = set()
    used_kw: set[str] = set()
    all_lists = [tailoring["internship_bullets"]] + [p["bullets"] for p in selected_projects]
    for blist in all_lists:
        for i, b in enumerate(blist):
            parts = b.split(None, 1)
            if len(parts) == 2:
                v = parts[0].strip(",.:;")
                if v.lower() in used_verbs or v.lower() in used_kw:
                    replacement = next(
                        (av for av in alt_verbs if av.lower() not in used_verbs and av.lower() not in used_kw),
                        v,
                    )
                    v = replacement
                used_verbs.add(v.lower())
                used_kw.add(v.lower())
                rest = parts[1]
                for kw, syns in action_synonyms.items():
                    if re.search(rf"\b{kw}\b", rest, flags=re.IGNORECASE):
                        if kw in used_kw:
                            syn = next((s for s in syns if s not in used_kw), syns[0])
                            used_kw.add(syn)
                            rest = re.sub(rf"\b{kw}\b", syn, rest, flags=re.IGNORECASE)
                        else:
                            used_kw.add(kw)
                blist[i] = f"{v} {rest}"

    # Enforce min 3, max 4 bullets per project
    for proj in selected_projects:
        proj["bullets"] = proj["bullets"][:4]

    internship_ctx = dict(prof.get("internship") or {})
    internship_ctx["bullets"] = tailoring["internship_bullets"]

    if jd_full_match:
        tailoring["skills"] = _apply_jd_full_match_skills(opp, tailoring["skills"])
        certs_str = f"Codegnan Full Stack & DSA Training, {_select_certifications(opp, profile=prof)}"
        ach_str = (
            "Codegnan Hackathon Winner (1st/40+ teams, Team Lead of 4 – KisanDirect), "
            "Hacktoberfest 2023 Contributor (4+ Merged PRs), "
            "Google Cloud Innovator & Arcade Participant (15+ Cloud Labs)"
        )
    else:
        certs_str = _select_certifications(opp, profile=prof)
        ach_str = prof.get("achievements", "")

    env = Environment(loader=FileSystemLoader(str(settings.templates_dir)))
    template = env.get_template("resume_ats.html")
    html = template.render(
        name=prof.get("name", ""),
        email=prof.get("email", ""),
        phone=prof.get("phone", ""),
        location=prof.get("location", ""),
        github=prof.get("github", ""),
        github_short=prof.get("github_short", ""),
        linkedin=prof.get("linkedin", ""),
        linkedin_short=prof.get("linkedin_short", ""),
        portfolio=prof.get("portfolio", ""),
        credly=prof.get("credly", ""),
        objective=tailoring["objective"],
        education=prof.get("education") or [],
        skills=tailoring["skills"],
        skill_rows=_order_skill_rows(opp, tailoring["skills"]),
        internship=internship_ctx,
        projects=selected_projects,
        certifications=certs_str,
        achievements=ach_str,
    )
    return html, tailoring


async def generate_tailored_pdf(
    opp: dict[str, Any], profile: dict[str, Any] | None = None, jd_full_match: bool = False
) -> dict[str, str]:
    """Render tailored ATS resume to PDF using Playwright Chromium."""
    from playwright.async_api import async_playwright

    prof = profile or CANDIDATE_FACTS
    html, tailoring = await render_resume_html(opp, profile=prof, jd_full_match=jd_full_match)
    company_slug = _slug(opp.get("company_or_client") or "Company", 24)
    role_slug = _slug(opp.get("title") or "Role", 36)
    pdf_filename = f"{company_slug}_{role_slug}_{opp['id']}.pdf"
    pdf_path = settings.resumes_dir / pdf_filename

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        # 710px matches exact A4 printable width (210mm - 22mm margins = 188mm = 710.55px)
        page = await browser.new_page(viewport={"width": 710, "height": 1060})
        await page.set_content(html, wait_until="load")
        await page.emulate_media(media="print")
        # Measure rendered line boxes via Range.getClientRects() and enforce full-line fill + 6-7 lines/entry
        fallback_groups = [list((prof.get("internship") or {}).get("bullets") or [])]
        for p_item in _select_projects(opp, limit=3, profile=prof):
            fallback_groups.append(list(p_item.get("bullets") or []))
        await page.evaluate("""(groups) => {
            const measure = (el) => {
                const r = document.createRange();
                r.selectNodeContents(el);
                const rects = r.getClientRects();
                const cw = el.getBoundingClientRect().width || 694;
                const lw = rects[rects.length - 1].width;
                return { lines: rects.length, ratio: lw / cw };
            };
            const uls = Array.from(document.querySelectorAll('ul'));
            uls.forEach((ul, uIdx) => {
                const fb = groups[uIdx] || [];
                let items = Array.from(ul.querySelectorAll('li'));
                // Never exceed 7 lines per entry: if 4 x 2-line = 8 lines, drop 4th bullet
                let totalLines = items.reduce((acc, el) => acc + measure(el).lines, 0);
                if (items.length > 3 && totalLines > 7) {
                    items[items.length - 1].remove();
                    items = Array.from(ul.querySelectorAll('li'));
                }
                items.forEach((el, j) => {
                    let m = measure(el);
                    if ((m.lines > 2 || m.ratio < 0.75) && j < fb.length) {
                        el.textContent = fb[j];
                        m = measure(el);
                    }
                    if (m.lines === 2 && m.ratio < 0.78) {
                        let html = el.innerHTML;
                        for (let i = 0; i < 6; i++) {
                            const sp = html.lastIndexOf(' ');
                            if (sp === -1) break;
                            const candidate = html.slice(0, sp) + '\\u00A0' + html.slice(sp + 1);
                            el.innerHTML = candidate;
                            const m2 = measure(el);
                            if (m2.lines > 2) { el.innerHTML = html; break; }
                            html = candidate;
                            if (m2.ratio >= 0.78) break;
                        }
                    }
                });
                totalLines = items.reduce((acc, el) => acc + measure(el).lines, 0);
                if (totalLines < 6) {
                    items.forEach((el, j) => {
                        if (measure(el).lines === 1 && j < fb.length) {
                            el.textContent = fb[j];
                        }
                    });
                }
            });
            const obj = document.querySelector('.objective');
            if (obj) {
                const r = document.createRange();
                r.selectNodeContents(obj);
                const rects = r.getClientRects();
                const cw = obj.getBoundingClientRect().width || 710;
                if (rects.length >= 2 && rects[rects.length - 1].width < cw * 0.68) {
                    let html = obj.innerHTML;
                    for (let i = 0; i < 6; i++) {
                        const sp = html.lastIndexOf(' ');
                        if (sp === -1) break;
                        const candidate = html.slice(0, sp) + '\\u00A0' + html.slice(sp + 1);
                        obj.innerHTML = candidate;
                        const r2 = document.createRange();
                        r2.selectNodeContents(obj);
                        const rects2 = r2.getClientRects();
                        if (rects2.length > rects.length) { obj.innerHTML = html; break; }
                        html = candidate;
                        if (rects2[rects2.length - 1].width >= cw * 0.72) break;
                    }
                }
            }
        }""", fallback_groups)
        # Incremental 4-stage 1-page A4 auto-fit guard (A4 printable height = 1062px at 96dpi)
        scroll_h = await page.evaluate("document.documentElement.scrollHeight")
        if scroll_h > 1015:
            await page.add_style_tag(content="header{margin-bottom:5px;} h2{margin-bottom:2.5px;} section{margin-bottom:4px;} .item{margin-bottom:2.5px;} .edu-item{margin-bottom:1.5px;}")
            scroll_h = await page.evaluate("document.documentElement.scrollHeight")
        if scroll_h > 1040:
            await page.evaluate("""() => {
                const c = document.getElementById('sec-certs');
                const a = document.getElementById('sec-ach');
                if (c && a) {
                    c.querySelector('h2').textContent = 'Certifications & Achievements';
                    const p1 = c.querySelector('p');
                    const p2 = a.querySelector('p');
                    if (p1 && p2) {
                        p1.innerHTML = '<strong>Certifications:</strong> ' + p1.innerHTML;
                        p2.innerHTML = '<strong>Achievements:</strong> ' + p2.innerHTML;
                        c.appendChild(p2);
                    }
                    a.remove();
                }
            }""")
            await page.add_style_tag(content="body{font-size:9.3pt;line-height:1.21;} li{font-size:9.1pt;} .objective{font-size:9.3pt;} .skills-list p{font-size:9.2pt;}")
            scroll_h = await page.evaluate("document.documentElement.scrollHeight")
        if scroll_h > 1055:
            await page.evaluate("""() => {
                for (const h2 of document.querySelectorAll('section h2')) {
                    if (h2.textContent.trim().toLowerCase() === 'projects') {
                        const items = h2.parentElement.querySelectorAll('.item');
                        if (items.length >= 3) {
                            const lis = items[items.length - 1].querySelectorAll('li');
                            if (lis.length > 2) lis[lis.length - 1].remove();
                        }
                    }
                }
            }""")
            scroll_h = await page.evaluate("document.documentElement.scrollHeight")
        if scroll_h > 1062:
            await page.evaluate("""() => {
                for (const h2 of document.querySelectorAll('section h2')) {
                    if (h2.textContent.trim().toLowerCase() === 'projects') {
                        const items = h2.parentElement.querySelectorAll('.item');
                        if (items.length > 2) items[items.length - 1].remove();
                    }
                }
            }""")
        await page.pdf(
            path=str(pdf_path),
            format="A4",
            print_background=True,
            margin={"top": "8mm", "bottom": "8mm", "left": "11mm", "right": "11mm"},
        )
        await browser.close()

    return {
        "pdf_path": str(pdf_path),
        "pdf_filename": pdf_filename,
        "cover_letter": tailoring["cover_letter"],
        "tailored_summary": tailoring["objective"],
    }
