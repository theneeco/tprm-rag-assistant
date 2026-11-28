"""Hybrid retrieval over policy chunks: local dense embeddings (Chroma) + BM25.

Questionnaire questions mix exact terms ("SOC 2", "TLS 1.2", "RTO") with
paraphrases ("how fast do you remove leavers' access?"). BM25 handles the
first, embeddings the second; reciprocal rank fusion (RRF) merges them.
Everything here runs locally: no policy text leaves the machine at this stage.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from rank_bm25 import BM25Okapi

from .ingest import Chunk, load_policies, policies_fingerprint

log = logging.getLogger(__name__)

COLLECTION = "acme_policies"
RRF_K = 60

STOPWORDS = set("""a an and are as at be been by can do does for from has have how
if in is it its of on or our that the their there these this to was we what when
where which who will with you your yours any all please describe provide""".split())

# Questionnaire jargon -> policy wording. Applied to queries for BM25 only.
SYNONYMS = {
    "mfa": "multi-factor authentication",
    "2fa": "multi-factor authentication",
    "dr": "disaster recovery",
    "bcp": "business continuity plan",
    "pentest": "penetration test",
    "pen": "penetration",
    "vapt": "vulnerability penetration test",
    "sdlc": "secure software development lifecycle",
    "dlp": "data loss prevention",
    "siem": "security information event management logs",
    "soc": "soc security operations",
    "byod": "personally owned mobile devices",
    "pii": "personal information npi",
    "npi": "personal information",
    "edr": "endpoint detection response malware",
    "antivirus": "malware endpoint",
    "vendor": "third party",
    "vendors": "third parties",
    "supplier": "third party",
    "subcontractor": "fourth party subcontractors",
    "sso": "single sign-on",
    "pam": "privileged access management",
    "rto": "recovery time objective",
    "rpo": "recovery point objective",
    "kms": "key management",
    "hsm": "hardware security modules key management",
    "offboarding": "termination leaver",
    "onboarding": "joiner new hires",
    "breach": "incident breach notification",
    "gdpr": "gdpr privacy personal data",
    "leaves": "termination leaver",
    "leaver": "termination",
    "departs": "termination leaver",
    "revoked": "disabled removed",
    "revoke": "disabled removed",
    "deprovisioning": "termination disabled removed",
    "tested": "testing exercises",
}


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower())
    out = []
    for t in tokens:
        if t in STOPWORDS:
            continue
        # crude stemming so "encrypted"/"encryption"/"encrypt" overlap
        for suffix in ("ation", "ions", "ing", "ed", "es"):
            if len(t) > 5 and t.endswith(suffix):
                t = t[: -len(suffix)]
                break
        else:
            if len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
                t = t[:-1]
        out.append(t)
    return out


def expand_query(q: str) -> str:
    extra = [SYNONYMS[w] for w in re.findall(r"[a-z0-9]+", q.lower()) if w in SYNONYMS]
    return q + " " + " ".join(extra) if extra else q


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float              # fused RRF score (relative, not calibrated)
    bm25_rank: int | None = None
    dense_rank: int | None = None
    dense_similarity: float | None = None


class PolicyRetriever:
    def __init__(self, policies_dir: Path, index_dir: Path, mode: str = "hybrid",
                 embedding_model: str = "BAAI/bge-small-en-v1.5"):
        self.policies_dir = Path(policies_dir)
        self.index_dir = Path(index_dir)
        self.mode = mode
        self.embedding_model_name = embedding_model
        self._embedder = None
        self._collection = None
        self.chunks: list[Chunk] = []
        self._by_id: dict[str, Chunk] = {}
        self._bm25: BM25Okapi | None = None

    # ------------------------------------------------------------ building
    def load(self, force_rebuild: bool = False) -> "PolicyRetriever":
        """Load the index, (re)building it if policies changed."""
        manifest_path = self.index_dir / "manifest.json"
        fingerprint = policies_fingerprint(self.policies_dir)
        manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
        stale = (force_rebuild or manifest.get("fingerprint") != fingerprint
                 or manifest.get("embedding_model") != self.embedding_model_name)

        self.chunks = load_policies(self.policies_dir)
        self._by_id = {c.chunk_id: c for c in self.chunks}
        # Headings are strong signals in policies, so they are weighted twice for BM25.
        self._bm25 = BM25Okapi([tokenize(f"{c.section} {c.search_text}") for c in self.chunks])

        if self.mode in ("hybrid", "dense"):
            try:
                self._init_dense(rebuild=stale or not manifest.get("dense_built"))
            except Exception as exc:  # model download blocked, no torch, etc.
                if self.mode == "dense":
                    raise
                log.warning("Dense retrieval unavailable (%s); falling back to BM25 only.", exc)
                self.mode = "bm25"

        self.index_dir.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps({
            "fingerprint": fingerprint,
            "embedding_model": self.embedding_model_name,
            "dense_built": self.mode in ("hybrid", "dense"),
            "chunks": len(self.chunks),
        }, indent=2))
        return self

    def _init_dense(self, rebuild: bool) -> None:
        import chromadb
        from sentence_transformers import SentenceTransformer

        self._embedder = SentenceTransformer(self.embedding_model_name)
        client = chromadb.PersistentClient(path=str(self.index_dir / "chroma"))
        if rebuild:
            try:
                client.delete_collection(COLLECTION)
            except Exception:
                pass
        self._collection = client.get_or_create_collection(
            COLLECTION, embedding_function=None, metadata={"hnsw:space": "cosine"})
        if rebuild or self._collection.count() != len(self.chunks):
            log.info("Embedding %d policy sections with %s", len(self.chunks), self.embedding_model_name)
            vectors = self._embedder.encode([c.search_text for c in self.chunks],
                                            normalize_embeddings=True, show_progress_bar=False)
            self._collection.upsert(
                ids=[c.chunk_id for c in self.chunks],
                embeddings=vectors.tolist(),
                documents=[c.text for c in self.chunks],
                metadatas=[{"policy_id": c.policy_id, "section": c.section} for c in self.chunks],
            )

    # ------------------------------------------------------------ querying
    def _query_prefix(self) -> str:
        # BGE models are trained with an instruction prefix on queries.
        return ("Represent this sentence for searching relevant passages: "
                if "bge" in self.embedding_model_name.lower() else "")

    def search(self, question: str, top_k: int = 6) -> list[RetrievedChunk]:
        if self._bm25 is None:
            self.load()
        pool = max(top_k * 3, 20)

        bm25_scores = self._bm25.get_scores(tokenize(expand_query(question)))
        bm25_order = sorted(range(len(self.chunks)), key=lambda i: -bm25_scores[i])[:pool]
        bm25_ranks = {self.chunks[i].chunk_id: r for r, i in enumerate(bm25_order)
                      if bm25_scores[i] > 0}

        dense_ranks: dict[str, int] = {}
        dense_sims: dict[str, float] = {}
        if self.mode in ("hybrid", "dense") and self._collection is not None:
            qv = self._embedder.encode([self._query_prefix() + question], normalize_embeddings=True)
            res = self._collection.query(query_embeddings=qv.tolist(), n_results=min(pool, len(self.chunks)))
            for r, (cid, dist) in enumerate(zip(res["ids"][0], res["distances"][0])):
                dense_ranks[cid] = r
                dense_sims[cid] = 1.0 - float(dist)

        if self.mode == "bm25":
            dense_ranks = {}
        if self.mode == "dense":
            bm25_ranks = {}

        fused: dict[str, float] = {}
        for ranks in (bm25_ranks, dense_ranks):
            for cid, r in ranks.items():
                fused[cid] = fused.get(cid, 0.0) + 1.0 / (RRF_K + r + 1)

        best = sorted(fused.items(), key=lambda kv: -kv[1])[:top_k]
        return [RetrievedChunk(chunk=self._by_id[cid], score=s,
                               bm25_rank=bm25_ranks.get(cid), dense_rank=dense_ranks.get(cid),
                               dense_similarity=dense_sims.get(cid))
                for cid, s in best]

    def get(self, chunk_id: str) -> Chunk | None:
        return self._by_id.get(chunk_id)
