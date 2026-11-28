"""High-level API used by the CLI and the web app."""
from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

from .answerer import Answer, QuestionAnswerer
from .config import Settings, load_settings
from .llm import get_provider
from .questionnaire import read_questions, write_answers
from .retriever import PolicyRetriever


class TPRMAssistant:
    def __init__(self, settings: Settings | None = None, rebuild_index: bool = False):
        self.settings = settings or load_settings()
        s = self.settings
        self.retriever = PolicyRetriever(
            s.policies_dir, s.index_dir, mode=s.retrieval.mode,
            embedding_model=s.retrieval.embedding_model,
        ).load(force_rebuild=rebuild_index)
        self.provider = get_provider(s.llm)
        self.answerer = QuestionAnswerer(self.retriever, self.provider, s.answering,
                                         top_k=s.retrieval.top_k)

    @property
    def run_info(self) -> dict:
        return {
            "provider": self.provider.name if self.provider else "retrieval_only",
            "model": self.provider.model if self.provider else "",
            "retrieval_mode": self.retriever.mode,
            "chunks": len(self.retriever.chunks),
        }

    def ask(self, question: str) -> Answer:
        return self.answerer.answer(question)

    def answer_questionnaire(self, src: str | Path, dst: str | Path, sheet: str | None = None,
                             question_col: str | None = None, workers: int = 4,
                             progress: Callable[[int, int, str], None] | None = None,
                             ) -> tuple[Path, list[Answer]]:
        layout, rows = read_questions(src, sheet=sheet, question_col=question_col)
        if not rows:
            raise ValueError("No questions found in the questionnaire.")

        # Local models serve one request at a time, and free tiers are rate-limited.
        limits = {"ollama": 1, "lmstudio": 1, "groq": 2, "gemini": 2}
        workers = max(1, min(workers, limits.get(self.settings.llm.provider, workers)))
        answers: list[Answer | None] = [None] * len(rows)
        done = 0
        lock = threading.Lock()

        def work(i: int) -> None:
            nonlocal done
            answers[i] = self.ask(rows[i].question)
            with lock:
                done += 1
                if progress:
                    progress(done, len(rows), rows[i].qid)

        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(work, range(len(rows))))

        labels = [a.citation_labels(self.retriever) for a in answers]
        out = write_answers(src, dst, layout, rows, answers, labels,
                            {**self.run_info, "source": Path(src).name})
        return out, answers
