from tprm_rag.answerer import QuestionAnswerer, build_user_prompt, unsupported_numbers

from conftest import FakeProvider

MFA_Q = "Is multi-factor authentication enforced for all remote access?"


def make(retriever, settings, response):
    return QuestionAnswerer(retriever, FakeProvider(lambda user: response), settings)


def test_grounded_answer_is_auto_drafted(retriever, answering_settings):
    qa = make(retriever, answering_settings, {
        "answer": "Yes",
        "explanation": "ACME Bank requires MFA for all remote access, privileged access and cloud services.",
        "citations": ["ACME-POL-003#4.5"], "confidence": 0.95, "reviewer_note": "",
    })
    a = qa.answer(MFA_Q)
    assert a.answer == "Yes"
    assert not a.needs_review
    assert a.citations == ["ACME-POL-003#4.5"]


def test_hallucinated_citation_is_dropped_and_flagged(retriever, answering_settings):
    qa = make(retriever, answering_settings, {
        "answer": "Yes", "explanation": "ACME Bank enforces MFA.",
        "citations": ["ACME-POL-999#1.1"], "confidence": 0.95, "reviewer_note": "",
    })
    a = qa.answer(MFA_Q)
    assert a.citations == []
    assert a.needs_review
    assert any("Dropped citations" in r for r in a.review_reasons)
    assert a.confidence <= 0.3


def test_invented_figures_are_flagged(retriever, answering_settings):
    qa = make(retriever, answering_settings, {
        "answer": "Yes",
        "explanation": "ACME Bank disables leaver access within 2 hours.",  # policy says 24 hours
        "citations": ["ACME-POL-003#4.3"], "confidence": 0.9, "reviewer_note": "",
    })
    a = qa.answer("How quickly is access removed for leavers?")
    assert a.needs_review
    assert any("Figures not found" in r and "2" in r for r in a.review_reasons)


def test_figures_from_policy_are_accepted():
    cited = "Critical within 15 days (and within 72 hours for internet-facing systems)"
    assert unsupported_numbers("Critical issues are fixed within 15 days, or 72 hours.", "", cited) == []
    assert unsupported_numbers("Fixed within 7 days.", "", cited) == ["7"]


def test_insufficient_information_always_needs_review(retriever, answering_settings):
    qa = make(retriever, answering_settings, {
        "answer": "Insufficient information",
        "explanation": "ACME Bank will follow up with details.", "citations": [],
        "confidence": 0.9, "reviewer_note": "Offshoring is not covered by policy.",
    })
    a = qa.answer("Do you use offshore development centres?")
    assert a.needs_review and a.status == "Needs review"


def test_non_standard_answer_is_normalised(retriever, answering_settings):
    qa = make(retriever, answering_settings, {
        "answer": "yes.", "explanation": "ACME Bank enforces MFA.",
        "citations": ["ACME-POL-003#4.5"], "confidence": 0.9, "reviewer_note": "",
    })
    assert qa.answer(MFA_Q).answer == "Yes"


def test_prompt_contains_question_and_chunk_ids(retriever):
    hits = retriever.search(MFA_Q, top_k=3)
    prompt = build_user_prompt(MFA_Q, hits)
    assert MFA_Q in prompt
    assert all(h.chunk.chunk_id in prompt for h in hits)


def test_retrieval_only_mode(retriever, answering_settings):
    qa = QuestionAnswerer(retriever, None, answering_settings)
    a = qa.answer(MFA_Q)
    assert a.needs_review and "ACME-POL-003#4.5" in a.citations
