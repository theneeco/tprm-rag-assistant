from pathlib import Path

import pytest

from tprm_rag.config import AnsweringSettings
from tprm_rag.llm import LLMProvider
from tprm_rag.retriever import PolicyRetriever

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def retriever(tmp_path_factory):
    # BM25 keeps the tests fast and offline (no embedding model download).
    return PolicyRetriever(ROOT / "policies", tmp_path_factory.mktemp("index"), mode="bm25").load()


class FakeProvider(LLMProvider):
    """Returns a canned response; `respond` can be swapped per test."""
    name = "fake"
    model = "fake-1"

    def __init__(self, respond):
        self.respond = respond
        self.calls = []

    def generate(self, system, user):
        self.calls.append((system, user))
        return self.respond(user)


@pytest.fixture
def answering_settings():
    return AnsweringSettings(review_threshold=0.7, review_partial_answers=True)
