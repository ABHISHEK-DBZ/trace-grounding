from __future__ import annotations

import json
import os
import re
import time
from abc import ABC, abstractmethod
from typing import Type, TypeVar

import requests
from pydantic import BaseModel, ValidationError

from traceforge.utils.logging import get_logger

logger = get_logger(__name__)
T = TypeVar("T", bound=BaseModel)


class MissingCredentialError(RuntimeError):
    """Raised when GEMINI_API_KEY is not configured for live synthesis."""


class LLMGenerationError(RuntimeError):
    """Raised when structured LLM generation fails after bounded retries."""


def strip_markdown_fences(raw: str) -> str:
    """Strip ```json ... ``` or ``` ... ``` markdown wrappers from LLM output."""
    text = raw.strip()
    fence_match = re.match(r"^```(?:json)?\s*\n(.*?)\n```\s*$", text, re.DOTALL | re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    return text


def extract_json_object(raw: str) -> str:
    """Extract JSON object substring if surrounded by extra prose."""
    cleaned = strip_markdown_fences(raw)
    if cleaned.startswith("{") and cleaned.endswith("}"):
        return cleaned
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        return cleaned[start : end + 1]
    return cleaned


def repair_json_escapes(json_text: str) -> str:
    """Escape invalid single backslashes (e.g. \\d, \\s, \\') inside LLM JSON strings."""
    return re.sub(r'\\(?!["\\/bfnrtu])', r'\\\\', json_text)


class LLMProvider(ABC):
    """Abstract structured-output LLM provider."""

    model_name: str

    @abstractmethod
    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[T],
        seed: int = 42,
    ) -> T:
        """Generate and validate a Pydantic v2 model response."""


class GeminiProvider(LLMProvider):
    """Google Gemini REST API provider with strict Pydantic v2 validation and retries."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
        max_retries: int = 3,
        timeout_sec: int = 90,
    ) -> None:
        self._api_key = api_key or os.environ.get("GEMINI_API_KEY") or ""
        self.model_name = model or os.environ.get("GEMINI_MODEL") or "gemini-2.5-flash"
        self.max_retries = max_retries
        self.timeout_sec = timeout_sec

    def validate_credentials(self) -> None:
        if not self._api_key.strip():
            raise MissingCredentialError(
                "GEMINI_API_KEY is unset. Set GEMINI_API_KEY in .env or environment to run live synthesis."
            )

    def _build_response_schema(self, response_model: Type[T]) -> dict:
        """Build a Gemini-compatible OpenAPI schema from a Pydantic v2 model."""
        raw = response_model.model_json_schema()
        props: dict[str, dict[str, str]] = {}
        for name, spec in (raw.get("properties") or {}).items():
            t = spec.get("type", "string")
            gtype = "INTEGER" if t == "integer" else "NUMBER" if t == "number" else "BOOLEAN" if t == "boolean" else "STRING"
            props[name] = {"type": gtype}
        return {
            "type": "OBJECT",
            "properties": props,
            "required": raw.get("required") or list(props.keys()),
        }

    def _call_api(self, system_prompt: str, user_prompt: str, response_model: Type[T], seed: int) -> str:
        self.validate_credentials()
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent?key={self._api_key}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": self._build_response_schema(response_model),
                "temperature": 0.2,
                "maxOutputTokens": 16384,
                "thinkingConfig": {"thinkingBudget": 1024},
                "seed": seed,
            },
        }
        resp = requests.post(url, json=payload, timeout=self.timeout_sec)
        if resp.status_code == 429 or resp.status_code >= 500:
            raise RuntimeError(f"Transient Gemini HTTP {resp.status_code}")
        if resp.status_code >= 400:
            raise LLMGenerationError(f"Gemini HTTP {resp.status_code}: {resp.text[:300]}")
        data = resp.json()
        candidates = data.get("candidates") or []
        if not candidates:
            raise LLMGenerationError("Gemini returned no candidates")
        parts = (candidates[0].get("content") or {}).get("parts") or []
        if not parts:
            raise LLMGenerationError("Gemini candidate had no content parts")
        return str(parts[0].get("text", ""))

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[T],
        seed: int = 42,
    ) -> T:
        self.validate_credentials()
        last_err: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                raw_text = self._call_api(system_prompt, user_prompt, response_model, seed)
                json_text = extract_json_object(raw_text)
                decoder = json.JSONDecoder(strict=False)
                try:
                    parsed, _ = decoder.raw_decode(json_text.lstrip())
                except json.JSONDecodeError:
                    parsed, _ = decoder.raw_decode(repair_json_escapes(json_text).lstrip())
                return response_model.model_validate(parsed)
            except MissingCredentialError:
                raise
            except (json.JSONDecodeError, ValidationError, RuntimeError, requests.RequestException) as exc:
                last_err = exc
                logger.warning(
                    "Gemini structured generation attempt %d/%d failed: %s",
                    attempt,
                    self.max_retries,
                    type(exc).__name__,
                )
                if attempt < self.max_retries:
                    time.sleep(min(2 ** attempt, 8))
        raise LLMGenerationError(
            f"Failed structured generation after {self.max_retries} attempts: {last_err}"
        )
