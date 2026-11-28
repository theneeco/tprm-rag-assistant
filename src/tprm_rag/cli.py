"""Command-line interface.

    tprm-rag index                      build or refresh the policy index
    tprm-rag ask "Do you enforce MFA?"  answer one question
    tprm-rag answer in.xlsx -o out.xlsx answer a whole questionnaire
    tprm-rag eval                       measure retrieval accuracy on the eval set
"""
from __future__ import annotations

import argparse
import logging
import sys
import textwrap
from pathlib import Path

from .config import load_settings
from .llm import PROVIDERS, LLMError


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass


def _settings(args):
    s = load_settings(args.config)
    if getattr(args, "provider", None):
        s.llm.provider = args.provider
    if getattr(args, "model", None):
        field = {"ollama": "ollama_model", "groq": "groq_model", "gemini": "gemini_model"}.get(
            s.llm.provider, "openai_model")
        setattr(s.llm, field, args.model)
    if getattr(args, "retrieval", None):
        s.retrieval.mode = args.retrieval
    if getattr(args, "top_k", None):
        s.retrieval.top_k = args.top_k
    return s


def cmd_index(args) -> int:
    from .retriever import PolicyRetriever
    s = _settings(args)
    r = PolicyRetriever(s.policies_dir, s.index_dir, s.retrieval.mode,
                        s.retrieval.embedding_model).load(force_rebuild=True)
    policies = sorted({c.policy_id for c in r.chunks})
    print(f"Indexed {len(r.chunks)} sections from {len(policies)} policies "
          f"(retrieval mode: {r.mode}) -> {s.index_dir}")
    return 0


def cmd_ask(args) -> int:
    from .pipeline import TPRMAssistant
    a = TPRMAssistant(_settings(args))
    ans = a.ask(args.question)
    w = textwrap.TextWrapper(width=100, initial_indent="  ", subsequent_indent="  ")
    print(f"\nQ: {args.question}\n")
    print(f"Answer:      {ans.answer or '(retrieval only)'}")
    print(f"Confidence:  {ans.confidence:.2f}   Status: {ans.status}")
    if ans.explanation:
        print("Explanation:\n" + w.fill(ans.explanation))
    print("Policy references:")
    for label in ans.citation_labels(a.retriever):
        print(f"  - {label}")
    if ans.review_reasons:
        print("Review flags:\n" + "\n".join(f"  - {r}" for r in ans.review_reasons))
    if ans.reviewer_note:
        print("Reviewer note:\n" + w.fill(ans.reviewer_note))
    if args.show_context:
        print("\nRetrieved sections:")
        for h in ans.retrieved:
            print(f"  [{h.score:.4f}] {h.chunk.citation}")
    return 0


def cmd_answer(args) -> int:
    from .pipeline import TPRMAssistant
    src = Path(args.questionnaire)
    dst = Path(args.output) if args.output else src.with_name(f"{src.stem}_answered.xlsx")
    a = TPRMAssistant(_settings(args))
    info = a.run_info
    print(f"Answering {src.name} with {info['provider']} {info['model']} "
          f"(retrieval: {info['retrieval_mode']})")

    def progress(done, total, qid):
        print(f"\r  {done}/{total} answered (last: {qid})   ", end="", flush=True)

    out, answers = a.answer_questionnaire(src, dst, sheet=args.sheet,
                                          question_col=args.question_column,
                                          workers=args.workers, progress=progress)
    review = sum(x.needs_review for x in answers)
    print(f"\nDone. {len(answers) - review} auto-drafted, {review} flagged for review -> {out}")
    return 0


def cmd_eval(args) -> int:
    import yaml
    from .retriever import PolicyRetriever
    s = _settings(args)
    r = PolicyRetriever(s.policies_dir, s.index_dir, s.retrieval.mode,
                        s.retrieval.embedding_model).load()
    cases = yaml.safe_load(Path(args.eval_file).read_text())
    k = s.retrieval.top_k
    hit1 = hitk = mrr = 0.0
    misses = []
    for case in cases:
        ids = [h.chunk.chunk_id for h in r.search(case["question"], top_k=k)]
        expected = set(case["expected"])
        rank = next((i for i, cid in enumerate(ids) if cid in expected), None)
        if rank is not None:
            hitk += 1
            hit1 += rank == 0
            mrr += 1 / (rank + 1)
        else:
            misses.append((case["question"], case["expected"], ids[:3]))
    n = len(cases)
    print(f"Retrieval eval ({r.mode}, k={k}, {n} questions)")
    print(f"  Hit@1: {hit1 / n:.0%}   Hit@{k}: {hitk / n:.0%}   MRR: {mrr / n:.3f}")
    for q, exp, got in misses:
        print(f"  MISS: {q}\n        expected {exp}, got {got}")
    return 0


def main(argv: list[str] | None = None) -> int:
    _load_dotenv()
    p = argparse.ArgumentParser(prog="tprm-rag", description="Answer TPRM questionnaires from your policy suite.")
    p.add_argument("--config", help="Path to config.yaml")
    p.add_argument("-v", "--verbose", action="store_true")
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp):
        sp.add_argument("--provider", choices=PROVIDERS)
        sp.add_argument("--model", help="Override the model name for the chosen provider")
        sp.add_argument("--retrieval", choices=["hybrid", "dense", "bm25"])
        sp.add_argument("--top-k", type=int)

    sp = sub.add_parser("index", help="Build or refresh the policy index")
    sp.add_argument("--retrieval", choices=["hybrid", "dense", "bm25"])
    sp.set_defaults(func=cmd_index)

    sp = sub.add_parser("ask", help="Answer a single question")
    sp.add_argument("question")
    sp.add_argument("--show-context", action="store_true", help="Print retrieved sections")
    common(sp)
    sp.set_defaults(func=cmd_ask)

    sp = sub.add_parser("answer", help="Answer an Excel questionnaire")
    sp.add_argument("questionnaire")
    sp.add_argument("-o", "--output")
    sp.add_argument("--sheet")
    sp.add_argument("--question-column", help="Header text of the question column, if not auto-detected")
    sp.add_argument("--workers", type=int, default=4)
    common(sp)
    sp.set_defaults(func=cmd_answer)

    sp = sub.add_parser("eval", help="Measure retrieval accuracy")
    sp.add_argument("--eval-file", default="samples/retrieval_eval.yaml")
    sp.add_argument("--retrieval", choices=["hybrid", "dense", "bm25"])
    sp.add_argument("--top-k", type=int)
    sp.set_defaults(func=cmd_eval)

    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(levelname)s %(message)s")
    try:
        return args.func(args)
    except (LLMError, FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
