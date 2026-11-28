"""Settings loaded from config.yaml with environment-variable overrides."""
from __future__ import annotations

import os
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass
class LLMSettings:
    provider: str = "ollama"
    ollama_model: str = "qwen2.5:7b"
    ollama_url: str = "http://localhost:11434"
    groq_model: str = "llama-3.3-70b-versatile"
    gemini_model: str = "gemini-flash-latest"
    openai_base_url: str = "http://localhost:1234/v1"
    openai_model: str = "local-model"
    temperature: float = 0.0
    max_tokens: int = 1024
    timeout_seconds: int = 120


@dataclass
class RetrievalSettings:
    mode: str = "hybrid"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    top_k: int = 6


@dataclass
class AnsweringSettings:
    review_threshold: float = 0.7
    review_partial_answers: bool = True
    review_no_answers: bool = True


@dataclass
class PathSettings:
    policies_dir: str = "policies"
    index_dir: str = ".index"


@dataclass
class Settings:
    llm: LLMSettings = field(default_factory=LLMSettings)
    retrieval: RetrievalSettings = field(default_factory=RetrievalSettings)
    answering: AnsweringSettings = field(default_factory=AnsweringSettings)
    paths: PathSettings = field(default_factory=PathSettings)
    root: Path = PROJECT_ROOT

    @property
    def policies_dir(self) -> Path:
        return self._resolve(self.paths.policies_dir)

    @property
    def index_dir(self) -> Path:
        return self._resolve(self.paths.index_dir)

    def _resolve(self, p: str) -> Path:
        path = Path(p).expanduser()
        return path if path.is_absolute() else self.root / path


ENV_OVERRIDES = {
    "TPRM_LLM_PROVIDER": ("llm", "provider"),
    "TPRM_OLLAMA_MODEL": ("llm", "ollama_model"),
    "TPRM_OLLAMA_URL": ("llm", "ollama_url"),
    "TPRM_GROQ_MODEL": ("llm", "groq_model"),
    "TPRM_GEMINI_MODEL": ("llm", "gemini_model"),
    "TPRM_OPENAI_BASE_URL": ("llm", "openai_base_url"),
    "TPRM_OPENAI_MODEL": ("llm", "openai_model"),
    "TPRM_RETRIEVAL_MODE": ("retrieval", "mode"),
    "TPRM_EMBEDDING_MODEL": ("retrieval", "embedding_model"),
    "TPRM_POLICIES_DIR": ("paths", "policies_dir"),
    "TPRM_INDEX_DIR": ("paths", "index_dir"),
}


def _apply(section_obj: Any, values: dict) -> None:
    valid = {f.name: f.type for f in fields(section_obj)}
    for key, value in (values or {}).items():
        if key not in valid:
            raise ValueError(f"Unknown config key: {key}")
        current = getattr(section_obj, key)
        if isinstance(current, bool):
            value = str(value).lower() in ("1", "true", "yes") if isinstance(value, str) else bool(value)
        elif isinstance(current, (int, float)) and not isinstance(current, bool):
            value = type(current)(value)
        setattr(section_obj, key, value)


def load_settings(config_path: str | Path | None = None) -> Settings:
    """Load config.yaml (if present) and apply TPRM_* environment overrides."""
    settings = Settings()
    path = Path(config_path) if config_path else PROJECT_ROOT / "config.yaml"
    if path.exists():
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        settings.root = path.resolve().parent
        for section in ("llm", "retrieval", "answering", "paths"):
            _apply(getattr(settings, section), data.get(section, {}))
    for env, (section, key) in ENV_OVERRIDES.items():
        if os.environ.get(env):
            _apply(getattr(settings, section), {key: os.environ[env]})
    return settings
