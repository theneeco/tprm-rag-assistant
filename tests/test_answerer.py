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


def test_no_answer_always_needs_review(retriever, answering_settings):
    # A wrong "No" denies a control the bank has (seen with qwen2.5:7b on the
    # 30-day critical vulnerability question), so every "No" goes to a human.
    qa = make(retriever, answering_settings, {
        "answer": "No",
        "explanation": "ACME Bank remediates critical vulnerabilities within 15 days.",
        "citations": ["ACME-POL-012#4.3"], "confidence": 0.95, "reviewer_note": "",
    })
    a = qa.answer("Are critical vulnerabilities remediated within 30 days?")
    assert a.needs_review
    assert any('"No" answer' in r for r in a.review_reasons)


def test_no_answer_flag_can_be_turned_off(retriever, answering_settings):
    answering_settings.review_no_answers = False
    qa = make(retriever, answering_settings, {
        "answer": "No",
        "explanation": "ACME Bank does not sell customer personal information.",
        "citations": ["ACME-POL-010#4.3"], "confidence": 0.95, "reviewer_note": "",
    })
    assert not qa.answer("Do you sell personal information?").needs_review


def test_chunk_ids_removed_from_customer_explanation(retriever, answering_settings):
    qa = make(retriever, answering_settings, {
        "answer": "Yes",
        "explanation": "ACME Bank requires MFA for all remote access, as stated in the Identity "
                       "and Access Management Policy (ACME-POL-003#4.5).",
        "citations": ["ACME-POL-003#4.5"], "confidence": 0.95, "reviewer_note": "",
    })
    a = qa.answer(MFA_Q)
    assert "ACME-POL" not in a.explanation
    assert a.explanation.endswith("Identity and Access Management Policy.")
    assert a.citations == ["ACME-POL-003#4.5"]  # still kept for the internal column


def test_strip_chunk_ids_patterns():
    from tprm_rag.answerer import strip_chunk_ids
    cases = {
        "Policies are reviewed annually. This is explicitly stated in ACME-POL-001#4.2.":
            "Policies are reviewed annually.",
        "Aligned to NIST CSF 2.0 and ISO/IEC 27001:2022, as stated in ACME-POL-001#4.1.":
            "Aligned to NIST CSF 2.0 and ISO/IEC 27001:2022.",
        "Changes are tested (ACME-POL-011#4.4, ACME-POL-011#1).": "Changes are tested.",
        "Media is sanitised as per ACME-POL-009#4.4.": "Media is sanitised.",
        # seen in run 3: left "This requirement is." behind
        "Passwords are 14 characters. This requirement is detailed in ACME-POL-003#4.4.":
            "Passwords are 14 characters.",
        "The IRP is tested annually. This testing is documented in ACME-POL-005#4.7 and "
        "ACME-POL-005#4.1.": "The IRP is tested annually.",
    }
    for raw, want in cases.items():
        assert strip_chunk_ids(raw) == want
    # safety net for phrasings the patterns do not know
    assert strip_chunk_ids("Keys rotate yearly. The control is set out by ACME-POL-004#4.5.") == "Keys rotate yearly."
    # ordinary sentences are untouched
    assert strip_chunk_ids("Logs are kept for one year.") == "Logs are kept for one year."


def test_prompt_separates_vendor_obligations_from_own_commitments():
    from tprm_rag.answerer import SYSTEM_PROMPT
    assert "FROM ITS OWN vendors" in SYSTEM_PROMPT
    assert "SHORTER or equal timeframe" in SYSTEM_PROMPT


def test_vendor_obligation_clause_is_flagged(retriever, answering_settings):
    # qwen2.5:7b answered "Yes, within 30 days" from the clause requiring ACME's
    # own vendors to return ACME data, even with the prompt rule in place.
    qa = make(retriever, answering_settings, {
        "answer": "Yes",
        "explanation": "ACME Bank returns or securely destroys data within 30 days and "
                       "provides a certificate of destruction.",
        "citations": ["ACME-POL-007#4.8"], "confidence": 1.0, "reviewer_note": "",
    })
    a = qa.answer("Will our data be returned or securely destroyed at the end of the contract?")
    assert a.needs_review
    assert any("own vendors" in r for r in a.review_reasons)


def test_own_commitment_is_not_flagged_as_vendor_rule(retriever, answering_settings):
    from tprm_rag.answerer import is_vendor_obligation
    assert not is_vendor_obligation(retriever.get("ACME-POL-003#4.5"))
    assert is_vendor_obligation(retriever.get("ACME-POL-005#4.3"))
