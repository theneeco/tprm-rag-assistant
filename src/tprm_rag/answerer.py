"""Turn a questionnaire question into a grounded, cited answer, with guardrails.

The LLM drafts; the guardrails decide whether a human must review it:
  * citations must point to excerpts that were actually retrieved
  * numbers in the explanation (days, hours, key lengths, TLS versions) must
    appear in the cited policy text, which catches invented SLAs
  * low confidence, "No", "Partial" and "Insufficient information" answers are flagged
  * answers relying on clauses about ACME Bank's own vendors are flagged
  * internal chunk ids are removed from the customer-facing explanation
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .config import AnsweringSettings
from .llm import ANSWER_VALUES, LLMError, LLMProvider
from .retriever import PolicyRetriever, RetrievedChunk

SYSTEM_PROMPT = """You are a senior GRC analyst at ACME Bank completing a third-party risk \
management (TPRM) security questionnaire sent by a customer or partner.

You will receive one question and excerpts from ACME Bank's approved policies. Answer using \
ONLY those excerpts.

Perspective: the question asks what ACME Bank itself does, or will commit to, as the service \
provider. Some policy clauses describe what ACME Bank requires FROM ITS OWN vendors and third \
parties (e.g. "Third parties must notify ACME Bank...", "the third party must return or destroy \
ACME Bank data"). Those clauses are not commitments ACME Bank makes to its customers and must \
never be used to answer "Yes" or "No" about ACME Bank's own obligations. If only such clauses \
apply, answer "Insufficient information".

Rules:
1. answer:
   - "Yes" if the excerpts clearly state ACME Bank has the control or practice asked about.
   - "No" if the excerpts clearly state ACME Bank does not, or the requirement contradicts policy \
(e.g. the question asks for a stricter timeframe than policy sets).
   - Compare timeframes carefully: if policy sets a SHORTER or equal timeframe than the one asked \
(e.g. policy 15 days, question 30 days), the requirement is met, so the answer is "Yes".
   - "Partial" if the excerpts cover only part of a multi-part question or a weaker version of it.
   - "Insufficient information" if the excerpts do not address the question. Never guess or rely \
on general knowledge about what banks usually do.
2. explanation: 2-4 sentences in a professional tone, written as "ACME Bank ...", that a \
customer can read. Include the concrete specifics from the policy (timeframes, standards, \
frequencies, algorithms). Do not mention "excerpts", "context" or chunk ids. Do not overstate: a \
policy requirement is not proof of a certification you were not told about. For "Insufficient \
information", write a short holding response saying ACME Bank will follow up.
3. citations: the chunk_ids (e.g. P003#4.5) of every excerpt you relied on. Only use ids \
that appear in the excerpts.
4. confidence: 0.9-1.0 if an excerpt answers directly; 0.6-0.8 if you had to combine or interpret; \
below 0.5 if support is weak.
5. reviewer_note: internal note for the GRC reviewer (gaps, assumptions, evidence worth attaching \
such as a SOC 2 report). Empty string if none."""


@dataclass
class Answer:
    question: str
    answer: str
    explanation: str
    citations: list[str]
    confidence: float
    needs_review: bool
    review_reasons: list[str] = field(default_factory=list)
    reviewer_note: str = ""
    retrieved: list[RetrievedChunk] = field(default_factory=list)
    provider: str = ""
    model: str = ""

    def citation_labels(self, retriever: PolicyRetriever) -> list[str]:
        out = []
        for cid in self.citations:
            c = retriever.get(cid)
            out.append(c.citation if c else cid)
        return out

    @property
    def status(self) -> str:
        return "Needs review" if self.needs_review else "Auto-drafted"


def build_user_prompt(question: str, hits: list[RetrievedChunk]) -> str:
    parts = [f"QUESTION:\n{question.strip()}\n", "POLICY EXCERPTS:"]
    for h in hits:
        c = h.chunk
        parts.append(f'<excerpt chunk_id="{c.chunk_id}" policy="{c.policy_title}" '
                     f'section="{c.section}">\n{c.text}\n</excerpt>')
    return "\n\n".join(parts)


CHUNK_ID = r"\bP\d{3}#\d+(?:\.\d+)*"
_IDS = rf"{CHUNK_ID}(?:(?:\s*,\s*|\s+and\s+){CHUNK_ID})*"
_ID_PATTERNS = [
    # "This is explicitly stated in P001#4.2."
    # "This requirement is detailed in P003#4.4."
    re.compile(rf"\s*(?:This|These|It|Both)(?: [\w-]+){{0,3}} (?:is|are) (?:explicitly |clearly |also |further )?"
               rf"(?:stated|detailed|documented|outlined|specified|covered|set out|described|defined|"
               rf"required|mandated)(?: in| by)? (?:the )?{_IDS}\.?", re.I),
    # " (P003#4.5)" or " (P011#4.4, P011#1)"
    re.compile(rf"\s*\(\s*{_IDS}\s*\)"),
    # ", as stated in P001#4.1" / "as per P009#4.4"
    re.compile(rf",?\s*(?:as )?(?:explicitly )?(?:stated|per|detailed|documented|outlined|specified|"
               rf"required by|set out|in line with)(?: in)? (?:the )?{_IDS}", re.I),
    re.compile(rf"\s*{_IDS}"),
]


def strip_chunk_ids(text: str) -> str:
    """Remove internal chunk ids (P003#4.5) from customer-facing text."""
    for pat in _ID_PATTERNS:
        text = pat.sub("", text)
    text = re.sub(r"\(\s*\)", "", text)
    text = re.sub(r"\s+([.,;])", r"\1", text)
    text = re.sub(r"([.,;])\1+", r"\1", text)
    text = re.sub(r",\.", ".", text)
    text = re.sub(r"\s{2,}", " ", text)
    text = re.sub(r",?\s+(?:and|or)\s*(?=[.;,])", "", text)  # "per PCI DSS and." -> "per PCI DSS."
    # safety net: drop a short sentence left dangling after an id was removed ("This testing is.")
    text = re.sub(r"(?:(?<=[.!?])|^)\s*[A-Z][^.!?]{0,40}\b(?:is|are|in|by|per|as)\.(?=\s|$)", "", text)
    return text.strip()


VENDOR_POLICY_ID = "P007"  # Third-Party Risk Management Policy
VENDOR_OBLIGATION = re.compile(r"\bthird[- ]part(?:y|ies)\b[^.]{0,80}\bmust\b", re.I)


def is_vendor_obligation(chunk) -> bool:
    """True for clauses describing what ACME Bank requires from its own vendors.

    These are easy for a model to misread as promises ACME Bank makes to its customers.
    """
    return chunk.policy_id == VENDOR_POLICY_ID or bool(VENDOR_OBLIGATION.search(chunk.text))


NUMBER = re.compile(r"\b\d+(?:\.\d+)?\b")


def unsupported_numbers(explanation: str, question: str, cited_text: str) -> list[str]:
    """Numbers in the explanation that appear neither in the cited policy text nor the question."""
    allowed = set(NUMBER.findall(cited_text)) | set(NUMBER.findall(question))
    found = []
    for n in NUMBER.findall(explanation):
        if n not in allowed and n not in found:
            found.append(n)
    return found


class QuestionAnswerer:
    def __init__(self, retriever: PolicyRetriever, provider: LLMProvider | None,
                 settings: AnsweringSettings, top_k: int = 6):
        self.retriever = retriever
        self.provider = provider
        self.settings = settings
        self.top_k = top_k

    def answer(self, question: str) -> Answer:
        hits = self.retriever.search(question, top_k=self.top_k)
        if self.provider is None:
            return self._retrieval_only(question, hits)
        try:
            raw = self.provider.generate(SYSTEM_PROMPT, build_user_prompt(question, hits))
        except LLMError:
            raise
        except Exception as exc:
            return Answer(question=question, answer="Insufficient information",
                          explanation="", citations=[], confidence=0.0, needs_review=True,
                          review_reasons=[f"LLM error: {exc}"], retrieved=hits,
                          provider=self.provider.name, model=self.provider.model)
        return self._apply_guardrails(question, raw, hits)

    # ---------------------------------------------------------------- internals
    def _apply_guardrails(self, question: str, raw: dict, hits: list[RetrievedChunk]) -> Answer:
        reasons: list[str] = []
        answer = str(raw.get("answer", "")).strip()
        if answer not in ANSWER_VALUES:
            # normalise e.g. "yes" / "YES." / "Not covered"
            lowered = answer.lower().strip(". ")
            answer = next((v for v in ANSWER_VALUES if v.lower() == lowered), "Insufficient information")
            reasons.append(f"Model returned non-standard answer '{raw.get('answer')}'")

        explanation = strip_chunk_ids(str(raw.get("explanation", "")).strip())
        try:
            confidence = max(0.0, min(1.0, float(raw.get("confidence", 0))))
        except (TypeError, ValueError):
            confidence = 0.0

        retrieved_ids = {h.chunk.chunk_id for h in hits}
        claimed = [str(c).strip() for c in raw.get("citations", []) or []]
        citations = [c for c in dict.fromkeys(claimed) if c in retrieved_ids]
        invalid = [c for c in claimed if c not in retrieved_ids]
        if invalid:
            reasons.append(f"Dropped citations not in retrieved policy text: {', '.join(invalid)}")

        if answer in ("Yes", "No", "Partial") and not citations:
            reasons.append("No valid policy citation supports this answer")
            confidence = min(confidence, 0.3)

        cited_text = " ".join(f"{c} {self.retriever.get(c).search_text}" for c in citations)
        bad_numbers = unsupported_numbers(explanation, question, cited_text) if citations else []
        if bad_numbers:
            reasons.append(f"Figures not found in cited policy text: {', '.join(bad_numbers)}")
            confidence = min(confidence, 0.5)

        if answer in ("Yes", "No", "Partial") and any(
                is_vendor_obligation(self.retriever.get(c)) for c in citations):
            reasons.append("Relies on a rule ACME Bank sets for its own vendors: confirm it is "
                           "also a commitment ACME Bank makes to this customer")

        if answer == "Insufficient information":
            reasons.append("Policies do not address this question")
        if answer == "No" and self.settings.review_no_answers:
            reasons.append('"No" answer: confirm before telling a customer')
        if answer == "Partial" and self.settings.review_partial_answers:
            reasons.append("Partial answer")
        if confidence < self.settings.review_threshold:
            reasons.append(f"Confidence {confidence:.2f} below threshold {self.settings.review_threshold}")

        return Answer(
            question=question, answer=answer, explanation=explanation, citations=citations,
            confidence=round(confidence, 2), needs_review=bool(reasons),
            review_reasons=list(dict.fromkeys(reasons)),
            reviewer_note=str(raw.get("reviewer_note", "") or "").strip(),
            retrieved=hits, provider=self.provider.name, model=self.provider.model,
        )

    def _retrieval_only(self, question: str, hits: list[RetrievedChunk]) -> Answer:
        top = hits[:3]
        return Answer(
            question=question, answer="", explanation="", citations=[h.chunk.chunk_id for h in top],
            confidence=0.0, needs_review=True,
            review_reasons=["Retrieval-only mode: answer manually from the referenced sections"],
            retrieved=hits, provider="retrieval_only", model="",
        )
