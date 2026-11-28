from tprm_rag.ingest import load_policies

from conftest import ROOT


def test_all_fifteen_policies_load():
    chunks = load_policies(ROOT / "policies")
    assert len({c.policy_id for c in chunks}) == 15


def test_chunks_are_section_level_and_citable():
    chunks = {c.chunk_id: c for c in load_policies(ROOT / "policies")}
    mfa = chunks["ACME-POL-003#4.5"]
    assert mfa.section == "4.5 Multi-Factor Authentication"
    assert "phishing-resistant" in mfa.text.lower()
    assert mfa.citation.startswith("ACME-POL-003 §4.5")


def test_noise_sections_are_skipped():
    chunks = load_policies(ROOT / "policies")
    sections = {c.section.lower() for c in chunks}
    assert not any("related documents" in s for s in sections)
    # "4. Policy Statements" is only a parent heading with no body of its own
    assert not any(s == "4 policy statements" for s in sections)
    assert "ACME-POL-010#3" in {c.chunk_id for c in chunks}
