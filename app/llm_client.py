"""Unified LLM client supporting Groq, Google Gemini, Anthropic Claude, and OpenAI with 4-provider fallback."""

from __future__ import annotations

import json
import re
from typing import Any

from app.config import settings


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        text = match.group(1)
    else:
        brace_match = re.search(r"\{.*\}", text, re.DOTALL)
        if brace_match:
            text = brace_match.group(0)
    return json.loads(text)


class LLMClient:
    def __init__(self) -> None:
        self.provider = settings.llm_provider

    def is_configured(self) -> bool:
        return bool(
            settings.groq_api_key
            or settings.gemini_api_key
            or settings.anthropic_api_key
            or settings.openai_api_key
        )

    def _provider_order(self, tier: str) -> list[str]:
        if tier == "pro":
            return ["gemini", "anthropic", "openai", "groq"]
        if self.provider == "groq":
            return ["groq", "gemini", "openai", "anthropic"]
        if self.provider == "anthropic":
            return ["anthropic", "groq", "gemini", "openai"]
        if self.provider == "openai":
            return ["openai", "groq", "gemini", "anthropic"]
        return ["gemini", "groq", "openai", "anthropic"]

    async def complete_json(
        self, prompt: str, tier: str = "fast"
    ) -> dict[str, Any] | None:
        """Call the configured LLM provider and return parsed JSON, or None if all fail."""
        if not self.is_configured():
            return None

        for prov in self._provider_order(tier):
            if prov == "groq" and settings.groq_api_key:
                try:
                    return await self._call_groq(prompt)
                except Exception:
                    continue
            if prov == "gemini" and settings.gemini_api_key:
                try:
                    return await self._call_gemini(prompt, tier)
                except Exception:
                    continue
            if prov == "anthropic" and settings.anthropic_api_key:
                try:
                    return await self._call_anthropic(prompt)
                except Exception:
                    continue
            if prov == "openai" and settings.openai_api_key:
                try:
                    return await self._call_openai(prompt, tier)
                except Exception:
                    continue
        return None

    async def _call_groq(self, prompt: str) -> dict[str, Any]:
        from groq import AsyncGroq

        client = AsyncGroq(api_key=settings.groq_api_key)
        resp = await client.chat.completions.create(
            model=settings.groq_fast_model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        return _extract_json(resp.choices[0].message.content or "{}")

    async def _call_gemini(self, prompt: str, tier: str) -> dict[str, Any]:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.gemini_api_key)
        model = (
            settings.gemini_pro_model if tier == "pro" else settings.gemini_fast_model
        )
        resp = await client.aio.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        return _extract_json(resp.text or "{}")

    async def _call_anthropic(self, prompt: str) -> dict[str, Any]:
        from anthropic import AsyncAnthropic

        client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        resp = await client.messages.create(
            model=settings.anthropic_pro_model,
            max_tokens=2048,
            temperature=0.2,
            messages=[
                {
                    "role": "user",
                    "content": f"{prompt}\n\nRespond with ONLY valid JSON.",
                }
            ],
        )
        text = "".join(
            block.text for block in resp.content if getattr(block, "type", "") == "text"
        )
        return _extract_json(text or "{}")

    async def _call_openai(self, prompt: str, tier: str) -> dict[str, Any]:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.openai_api_key)
        model = (
            settings.openai_pro_model if tier == "pro" else settings.openai_fast_model
        )
        resp = await client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        return _extract_json(resp.choices[0].message.content or "{}")


llm_client = LLMClient()
