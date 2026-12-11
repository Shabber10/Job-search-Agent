"""Base types and keyword filters for multi-platform collectors."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class RawOpportunity:
    source: str
    post_type: str  # "job" | "freelance" | "social_post"
    title: str
    company_or_client: str
    url: str
    location: str = "Not specified"
    work_mode: str = "Not specified"
    salary_raw: str = ""
    deadline: str = ""
    raw_description: str = ""
    tags: list[str] = field(default_factory=list)


RELEVANT_KEYWORDS = (
    "python", "flask", "django", "fastapi", "react", "javascript", "typescript",
    "node", "express", "full stack", "fullstack", "backend", "software engineer",
    "developer", "ai", "genai", "llm", "automation", "qa", "selenium", "appium",
)


def is_relevant_text(text: str) -> bool:
    low = (text or "").lower()
    return any(k in low for k in RELEVANT_KEYWORDS)
