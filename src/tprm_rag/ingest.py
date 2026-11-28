"""Load Markdown policies and split them into citable, section-level chunks.

Each chunk is one policy section (for example "4.5 Multi-Factor Authentication"),
so every answer can cite a precise policy and section rather than a vague document.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import yaml

FRONT_MATTER = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
HEADING = re.compile(r"^(#{2,3})\s+(.+?)\s*$", re.MULTILINE)
# Sections that add noise to retrieval rather than answering questions.
SKIP_SECTIONS = {"related documents", "revision history"}


@dataclass
class Chunk:
    chunk_id: str          # e.g. "ACME-POL-003#4.5"
    policy_id: str         # e.g. "ACME-POL-003"
    policy_title: str
    section: str           # e.g. "4.5 Multi-Factor Authentication"
    text: str              # section body
    version: str
    source_file: str

    @property
    def citation(self) -> str:
        return f"{self.policy_id} §{self.section} ({self.policy_title})"

    @property
    def search_text(self) -> str:
        """Text used for indexing: policy title and heading give the chunk context."""
        return f"{self.policy_title}. {self.section}. {self.text}"

    def to_dict(self) -> dict:
        return asdict(self)


def parse_policy(path: Path) -> list[Chunk]:
    raw = path.read_text(encoding="utf-8")
    meta: dict = {}
    m = FRONT_MATTER.match(raw)
    if m:
        meta = yaml.safe_load(m.group(1)) or {}
        raw = raw[m.end():]

    policy_id = str(meta.get("policy_id") or path.stem)
    title = str(meta.get("title") or path.stem.replace("-", " ").title())
    version = str(meta.get("version", ""))

    headings = list(HEADING.finditer(raw))
    chunks: list[Chunk] = []
    for i, h in enumerate(headings):
        section = re.sub(r"^(\d+)\.\s+", r"\1 ", h.group(2).strip())  # "2. Scope" -> "2 Scope"
        end = headings[i + 1].start() if i + 1 < len(headings) else len(raw)
        body = raw[h.end():end].strip()
        name = re.sub(r"^[\d.]+\s+", "", section).lower()
        if not body or name in SKIP_SECTIONS:
            continue
        number = section.split(" ", 1)[0]
        chunks.append(Chunk(
            chunk_id=f"{policy_id}#{number}",
            policy_id=policy_id,
            policy_title=title,
            section=section,
            text=body,
            version=version,
            source_file=path.name,
        ))
    return chunks


def load_policies(policies_dir: Path) -> list[Chunk]:
    files = sorted(policies_dir.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"No Markdown policies found in {policies_dir}")
    chunks: list[Chunk] = []
    for f in files:
        chunks.extend(parse_policy(f))
    ids = [c.chunk_id for c in chunks]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"Duplicate section ids (check policy_id/section numbering): {sorted(dupes)}")
    return chunks


def policies_fingerprint(policies_dir: Path) -> str:
    """Hash of all policy files, used to detect when the index is stale."""
    h = hashlib.sha256()
    for f in sorted(policies_dir.glob("*.md")):
        h.update(f.name.encode())
        h.update(f.read_bytes())
    return h.hexdigest()
