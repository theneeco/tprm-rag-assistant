"""LLM providers. Every option here is free to run. Each returns a dict matching ANSWER_SCHEMA.

- OllamaProvider (default): any local model served by Ollama. Free, and nothing
  leaves the machine.
- OpenAICompatibleProvider: any OpenAI-compatible chat API. Presets are included for
  two hosted free tiers (Groq, Google Gemini) and for LM Studio (local). Use a free
  tier only with non-sensitive data such as the fictional ACME Bank policies.
"""
from __future__ import annotations

import json
import os
import re
import time
from abc import ABC, abstractmethod

import requests

from .config import LLMSettings

ANSWER_VALUES = ["Yes", "No", "Partial", "Insufficient information"]

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {
            "type": "string",
            "enum": ANSWER_VALUES,
            "description": "Yes/No/Partial based strictly on the policy excerpts; "
                           "'Insufficient information' if the excerpts do not address the question.",
        },
        "explanation": {
            "type": "string",
            "description": "2-4 sentence response suitable to send to the customer, written as ACME Bank.",
        },
        "citations": {
            "type": "array",
            "items": {"type": "string"},
            "description": "chunk_ids of the excerpts that support the answer, e.g. 'ACME-POL-003#4.5'.",
        },
        "confidence": {
            "type": "number",
            "description": "0.0-1.0: how fully the excerpts support the answer.",
        },
        "reviewer_note": {
            "type": "string",
            "description": "Internal note for the GRC reviewer: gaps, assumptions or evidence to attach. Empty if none.",
        },
    },
    "required": ["answer", "explanation", "citations", "confidence", "reviewer_note"],
}

JSON_INSTRUCTION = (
    "\n\nRespond with ONLY a JSON object, no other text, with exactly these keys:\n"
    + json.dumps({k: v.get("description", "") for k, v in ANSWER_SCHEMA["properties"].items()}, indent=1)
    + f'\n"answer" must be one of: {ANSWER_VALUES}.'
)

# Free OpenAI-compatible endpoints. Model names change over time: check the provider's
# model list and override with --model or config.yaml if a default stops working.
PRESETS = {
    "groq": {"base_url": "https://api.groq.com/openai/v1", "key_env": "GROQ_API_KEY"},
    "gemini": {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
               "key_env": "GEMINI_API_KEY"},
    "lmstudio": {"base_url": "http://localhost:1234/v1", "key_env": None},
}


class LLMError(RuntimeError):
    pass


class LLMProvider(ABC):
    name: str = "base"
    model: str = ""

    @abstractmethod
    def generate(self, system: str, user: str) -> dict:
        """Return a dict matching ANSWER_SCHEMA."""


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self, settings: LLMSettings):
        self.url = settings.ollama_url.rstrip("/")
        self.model = settings.ollama_model
        self.temperature = settings.temperature
        self.timeout = settings.timeout_seconds
        self.max_tokens = settings.max_tokens

    def generate(self, system: str, user: str) -> dict:
        payload = {
            "model": self.model,
            "stream": False,
            "format": ANSWER_SCHEMA,  # Ollama >= 0.5 constrains output to this JSON schema
            "options": {"temperature": self.temperature, "num_predict": self.max_tokens},
            "messages": [
                {"role": "system", "content": system + JSON_INSTRUCTION},
                {"role": "user", "content": user},
            ],
        }
        try:
            r = requests.post(f"{self.url}/api/chat", json=payload, timeout=self.timeout)
        except requests.ConnectionError as exc:
            raise LLMError(f"Cannot reach Ollama at {self.url}. Is the Ollama app running?") from exc
        if r.status_code == 404:
            raise LLMError(f"Model '{self.model}' not found. Run: ollama pull {self.model}")
        r.raise_for_status()
        return parse_json_loose(r.json()["message"]["content"])


class OpenAICompatibleProvider(LLMProvider):
    """Calls POST {base_url}/chat/completions. Retries on 429 so free-tier rate limits
    slow the run down instead of failing it."""

    def __init__(self, settings: LLMSettings, preset: str | None = None):
        cfg = PRESETS.get(preset or "", {})
        self.name = preset or "openai_compatible"
        self.base_url = (cfg.get("base_url") or settings.openai_base_url).rstrip("/")
        self.model = {"groq": settings.groq_model, "gemini": settings.gemini_model}.get(
            preset, settings.openai_model)
        key_env = cfg.get("key_env", "OPENAI_COMPATIBLE_API_KEY") if preset else "OPENAI_COMPATIBLE_API_KEY"
        self.api_key = os.environ.get(key_env) if key_env else None
        if key_env and preset in ("groq", "gemini") and not self.api_key:
            signup = {"groq": "https://console.groq.com/keys",
                      "gemini": "https://aistudio.google.com/apikey"}[preset]
            raise LLMError(f"{key_env} is not set. Get a free key at {signup} and add it to .env.")
        self.temperature = settings.temperature
        self.max_tokens = settings.max_tokens
        self.timeout = settings.timeout_seconds
        self.max_retries = 6

    def generate(self, system: str, user: str) -> dict:
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system + JSON_INSTRUCTION},
                {"role": "user", "content": user},
            ],
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        url = f"{self.base_url}/chat/completions"

        for attempt in range(self.max_retries + 1):
            try:
                r = requests.post(url, json=payload, headers=headers, timeout=self.timeout)
            except requests.ConnectionError as exc:
                raise LLMError(f"Cannot reach {self.base_url}.") from exc
            if r.status_code == 429 and attempt < self.max_retries:
                # Free-tier rate limit: wait as instructed, else back off exponentially.
                wait = _retry_after(r) or min(60, 2 ** (attempt + 1))
                time.sleep(wait)
                continue
            if r.status_code in (401, 403):
                raise LLMError(f"{self.name}: API key rejected ({r.status_code}). Check your .env.")
            if r.status_code == 404:
                raise LLMError(f"{self.name}: model '{self.model}' not found. Pick one from the "
                               f"provider's model list and set it with --model.")
            r.raise_for_status()
            return parse_json_loose(r.json()["choices"][0]["message"]["content"] or "")
        raise LLMError(f"{self.name}: still rate-limited after {self.max_retries} retries. "
                       f"Try again later or lower --workers.")


def _retry_after(r) -> float | None:
    try:
        return float(r.headers.get("retry-after"))
    except (TypeError, ValueError):
        return None


def parse_json_loose(text: str) -> dict:
    """Parse JSON, tolerating code fences or prose around it (smaller local models)."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
    raise LLMError(f"Model output was not valid JSON: {text[:200]}")


PROVIDERS = ["ollama", "groq", "gemini", "lmstudio", "openai_compatible", "retrieval_only"]


def get_provider(settings: LLMSettings) -> LLMProvider | None:
    """Return the configured provider, or None for retrieval-only mode."""
    p = settings.provider.lower()
    if p == "ollama":
        return OllamaProvider(settings)
    if p in PRESETS:
        return OpenAICompatibleProvider(settings, preset=p)
    if p == "openai_compatible":
        return OpenAICompatibleProvider(settings)
    if p in ("retrieval_only", "none"):
        return None
    raise ValueError(f"Unknown LLM provider '{settings.provider}'. Use one of: {', '.join(PROVIDERS)}.")
