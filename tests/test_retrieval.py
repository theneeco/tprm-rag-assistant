from pathlib import Path

import pytest
import yaml

from tprm_rag.retriever import expand_query, tokenize

from conftest import ROOT

CASES = yaml.safe_load((ROOT / "samples" / "retrieval_eval.yaml").read_text())


def test_tokenize_stems_and_drops_stopwords():
    assert tokenize("Is the data encrypted?") == tokenize("data encrypt")
    assert "the" not in tokenize("the policy")


def test_expand_query_adds_policy_wording():
    assert "multi-factor authentication" in expand_query("Do you use MFA?")


@pytest.mark.parametrize("case", CASES, ids=[c["question"][:50] for c in CASES])
def test_expected_section_in_top_6(retriever, case):
    ids = [h.chunk.chunk_id for h in retriever.search(case["question"], top_k=6)]
    assert set(case["expected"]) & set(ids), f"got {ids}"


def test_index_is_rebuilt_when_policies_change(tmp_path):
    from tprm_rag.retriever import PolicyRetriever
    pol = tmp_path / "policies"
    pol.mkdir()
    (pol / "a.md").write_text("---\npolicy_id: T-1\ntitle: Test\n---\n## 1. Purpose\nAlpha bravo.\n")
    r = PolicyRetriever(pol, tmp_path / "idx", mode="bm25").load()
    assert len(r.chunks) == 1
    (pol / "a.md").write_text("---\npolicy_id: T-1\ntitle: Test\n---\n## 1. Purpose\nA.\n## 2. Scope\nB.\n")
    r2 = PolicyRetriever(pol, tmp_path / "idx", mode="bm25").load()
    assert len(r2.chunks) == 2
