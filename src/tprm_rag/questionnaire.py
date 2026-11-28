"""Read TPRM questionnaires from Excel and write the answers back.

Customer questionnaires vary in layout, so the header row and columns are
detected by name. Answers are written into the questionnaire's own
Response/Comments columns when they exist, so the file can be returned to the
customer as-is; reviewer-only columns are added to the right.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

QUESTION_ALIASES = ["question", "questions", "control question", "requirement", "query",
                    "assessment question", "security question", "description"]
ID_ALIASES = ["id", "#", "no", "no.", "ref", "reference", "question id", "control id", "q#", "item"]
CATEGORY_ALIASES = ["category", "domain", "section", "control domain", "area", "topic"]
RESPONSE_ALIASES = ["response", "answer", "yes/no", "response (yes/no)", "response (yes/no/n/a)",
                    "vendor response", "yes / no", "y/n"]
COMMENT_ALIASES = ["comments", "comment", "explanation", "justification", "remarks",
                   "vendor comments", "additional information", "details"]

FILL_REVIEW = PatternFill("solid", start_color="FFF4CE")   # amber
FILL_OK = PatternFill("solid", start_color="E2F0D9")       # green
FILL_HEADER = PatternFill("solid", start_color="1F3864")


def _norm(v) -> str:
    return re.sub(r"\s+", " ", str(v or "")).strip().lower()


def _match(header: str, aliases: list[str]) -> bool:
    h = _norm(header)
    return h in aliases or any(h.startswith(a + " ") or h.startswith(a + "(") for a in aliases)


@dataclass
class QuestionRow:
    row: int
    qid: str
    category: str
    question: str


@dataclass
class Layout:
    sheet: str
    header_row: int
    question_col: int
    id_col: int | None
    category_col: int | None
    response_col: int | None
    comment_col: int | None


def detect_layout(ws: Worksheet, question_col: str | None = None) -> Layout:
    for r in range(1, min(ws.max_row, 30) + 1):
        headers = {c: ws.cell(r, c).value for c in range(1, ws.max_column + 1)}
        if question_col:
            q = next((c for c, v in headers.items() if _norm(v) == _norm(question_col)), None)
        else:
            # exact header names first, then prefixes ("Question text"), never id columns
            q = next((c for c, v in headers.items() if _norm(v) in QUESTION_ALIASES), None) or \
                next((c for c, v in headers.items()
                      if _match(v, QUESTION_ALIASES) and _norm(v) not in ID_ALIASES), None)
        if q is None:
            continue

        def find(aliases):
            return next((c for c, v in headers.items() if c != q and _match(v, aliases)), None)

        return Layout(sheet=ws.title, header_row=r, question_col=q, id_col=find(ID_ALIASES),
                      category_col=find(CATEGORY_ALIASES), response_col=find(RESPONSE_ALIASES),
                      comment_col=find(COMMENT_ALIASES))
    raise ValueError(f"Could not find a question column in sheet '{ws.title}'. "
                     f"Use --question-column to name it.")


def read_questions(path: str | Path, sheet: str | None = None,
                   question_col: str | None = None) -> tuple[Layout, list[QuestionRow]]:
    wb = load_workbook(path)
    ws = wb[sheet] if sheet else _pick_sheet(wb, question_col)
    layout = detect_layout(ws, question_col)
    rows: list[QuestionRow] = []
    for r in range(layout.header_row + 1, ws.max_row + 1):
        q = ws.cell(r, layout.question_col).value
        if q is None or not str(q).strip():
            continue
        qid = ws.cell(r, layout.id_col).value if layout.id_col else None
        cat = ws.cell(r, layout.category_col).value if layout.category_col else None
        rows.append(QuestionRow(row=r, qid=str(qid or f"R{r}"), category=str(cat or ""),
                                question=str(q).strip()))
    return layout, rows


def _pick_sheet(wb, question_col):
    for ws in wb.worksheets:
        try:
            detect_layout(ws, question_col)
            return ws
        except ValueError:
            continue
    raise ValueError("No sheet with a recognisable question column was found.")


def write_answers(src: str | Path, dst: str | Path, layout: Layout, rows: list[QuestionRow],
                  answers: list, citation_labels: list[list[str]], run_info: dict) -> Path:
    """Write answers into a copy of the questionnaire, plus a Run Summary sheet."""
    wb = load_workbook(src)
    ws = wb[layout.sheet]
    hr = layout.header_row

    next_col = ws.max_column + 1

    def ensure_col(existing: int | None, title: str, width: int) -> int:
        nonlocal next_col
        if existing:
            return existing
        col = next_col
        next_col += 1
        cell = ws.cell(hr, col, title)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = FILL_HEADER
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(col)].width = width
        return col

    resp_col = ensure_col(layout.response_col, "Response", 14)
    comm_col = ensure_col(layout.comment_col, "Explanation", 70)
    ref_col = ensure_col(None, "Policy Reference (internal)", 45)
    conf_col = ensure_col(None, "Confidence (internal)", 12)
    status_col = ensure_col(None, "Review Status (internal)", 16)
    note_col = ensure_col(None, "Reviewer Notes (internal)", 50)

    wrap = Alignment(wrap_text=True, vertical="top")
    for qr, ans, labels in zip(rows, answers, citation_labels):
        fill = FILL_REVIEW if ans.needs_review else FILL_OK
        notes = "; ".join(ans.review_reasons + ([ans.reviewer_note] if ans.reviewer_note else []))
        values = {resp_col: ans.answer, comm_col: ans.explanation, ref_col: "\n".join(labels),
                  conf_col: ans.confidence, status_col: ans.status, note_col: notes}
        for col, val in values.items():
            cell = ws.cell(qr.row, col, val)
            cell.alignment = wrap
        ws.cell(qr.row, status_col).fill = fill
        ws.cell(qr.row, resp_col).fill = fill

    _write_summary(wb, answers, run_info)
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    wb.save(dst)
    return dst


def _write_summary(wb, answers: list, run_info: dict) -> None:
    if "Run Summary" in wb.sheetnames:
        del wb["Run Summary"]
    ws = wb.create_sheet("Run Summary")
    total = len(answers)
    review = sum(a.needs_review for a in answers)
    counts = {}
    for a in answers:
        counts[a.answer or "(blank)"] = counts.get(a.answer or "(blank)", 0) + 1
    lines = [
        ("TPRM RAG Assistant: run summary", ""),
        ("Generated", datetime.now().strftime("%Y-%m-%d %H:%M")),
        ("Source questionnaire", run_info.get("source", "")),
        ("LLM provider", run_info.get("provider", "")),
        ("Model", run_info.get("model", "")),
        ("Retrieval mode", run_info.get("retrieval_mode", "")),
        ("Policy sections indexed", run_info.get("chunks", "")),
        ("", ""),
        ("Questions answered", total),
        ("Auto-drafted", total - review),
        ("Needs review", review),
    ] + [(f"Answer: {k}", v) for k, v in sorted(counts.items())] + [
        ("", ""),
        ("Important", "All answers are AI-drafted from ACME Bank policies and must be reviewed by "
                      "the GRC team before release. Remove the '(internal)' columns before "
                      "returning the questionnaire to the customer."),
    ]
    for i, (k, v) in enumerate(lines, start=1):
        ws.cell(i, 1, k).font = Font(bold=True)
        ws.cell(i, 2, v).alignment = Alignment(wrap_text=True)
    ws["A1"].font = Font(bold=True, size=14)
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 90
