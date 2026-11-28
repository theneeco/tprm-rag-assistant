from types import SimpleNamespace

import pytest

from tprm_rag import llm
from tprm_rag.config import LLMSettings

ANSWER = {"answer": "Yes", "explanation": "x", "citations": [], "confidence": 1, "reviewer_note": ""}


def resp(status=200, content=None, headers=None):
    body = {"choices": [{"message": {"content": content}}]}
    return SimpleNamespace(status_code=status, headers=headers or {},
                           raise_for_status=lambda: None, json=lambda: body)


def test_ollama_provider_sends_schema_and_parses(monkeypatch):
    sent = {}

    def fake_post(url, json, timeout):
        sent.update(url=url, payload=json)
        return SimpleNamespace(status_code=200, raise_for_status=lambda: None,
                               json=lambda: {"message": {"content": '```json\n{"answer": "No"}\n```'}})

    monkeypatch.setattr(llm.requests, "post", fake_post)
    p = llm.OllamaProvider(LLMSettings(ollama_model="qwen2.5:7b"))
    assert p.generate("sys", "user") == {"answer": "No"}
    assert sent["url"].endswith("/api/chat")
    assert sent["payload"]["format"] is llm.ANSWER_SCHEMA
    assert sent["payload"]["model"] == "qwen2.5:7b"


def test_ollama_unreachable_gives_helpful_error(monkeypatch):
    def boom(*a, **k):
        raise llm.requests.ConnectionError()
    monkeypatch.setattr(llm.requests, "post", boom)
    with pytest.raises(llm.LLMError, match="Ollama"):
        llm.OllamaProvider(LLMSettings()).generate("s", "u")


def test_groq_preset_uses_free_endpoint_and_json_mode(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    sent = {}

    def fake_post(url, json, headers, timeout):
        sent.update(url=url, payload=json, headers=headers)
        return resp(content='{"answer": "Yes"}')

    monkeypatch.setattr(llm.requests, "post", fake_post)
    p = llm.get_provider(LLMSettings(provider="groq", groq_model="some-model"))
    assert p.generate("sys", "user") == {"answer": "Yes"}
    assert sent["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert sent["payload"]["response_format"] == {"type": "json_object"}
    assert sent["payload"]["model"] == "some-model"
    assert sent["headers"]["Authorization"] == "Bearer test-key"
    assert "JSON object" in sent["payload"]["messages"][0]["content"]


def test_free_tier_rate_limit_is_retried(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    calls = iter([resp(429, headers={"retry-after": "1"}), resp(429), resp(content='{"answer": "No"}')])
    monkeypatch.setattr(llm.requests, "post", lambda *a, **k: next(calls))
    p = llm.get_provider(LLMSettings(provider="gemini"))
    assert p.generate("s", "u") == {"answer": "No"}


def test_missing_free_key_explains_where_to_get_one(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(llm.LLMError, match="console.groq.com"):
        llm.get_provider(LLMSettings(provider="groq"))


def test_lmstudio_needs_no_key(monkeypatch):
    p = llm.get_provider(LLMSettings(provider="lmstudio"))
    assert p.api_key is None and p.base_url == "http://localhost:1234/v1"


def test_get_provider_retrieval_only_and_unknown():
    assert llm.get_provider(LLMSettings(provider="retrieval_only")) is None
    with pytest.raises(ValueError):
        llm.get_provider(LLMSettings(provider="anthropic"))


def test_default_provider_is_free_local():
    assert LLMSettings().provider == "ollama"
