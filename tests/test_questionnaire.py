from openpyxl import Workbook, load_workbook

from tprm_rag.answerer import Answer
from tprm_rag.questionnaire import read_questions, write_answers

from conftest import ROOT

SAMPLE = ROOT / "samples" / "sample_vendor_questionnaire.xlsx"


def test_detects_header_below_title_block():
    layout, rows = read_questions(SAMPLE)
    assert layout.header_row == 5
    assert layout.response_col == 4 and layout.comment_col == 5
    assert len(rows) == 40
    assert rows[0].qid == "Q01" and rows[0].category == "Governance"


def test_question_id_column_is_not_mistaken_for_question(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws.append(["Question ID", "Question", "Answer"])
    ws.append(["A.1", "Do you encrypt data at rest?", None])
    p = tmp_path / "q.xlsx"
    wb.save(p)
    layout, rows = read_questions(p)
    assert layout.question_col == 2 and layout.id_col == 1 and layout.response_col == 3
    assert rows[0].question == "Do you encrypt data at rest?"


def test_writes_answers_into_existing_columns(tmp_path):
    layout, rows = read_questions(SAMPLE)
    rows = rows[:2]
    answers = [
        Answer(question=r.question, answer="Yes", explanation="ACME Bank does.", citations=["X#1"],
               confidence=0.9, needs_review=i == 1, review_reasons=["Partial answer"] if i else [])
        for i, r in enumerate(rows)
    ]
    out = write_answers(SAMPLE, tmp_path / "out.xlsx", layout, rows, answers,
                        [["Policy X §1"], ["Policy X §1"]], {"provider": "fake"})
    wb = load_workbook(out)
    ws = wb["Security Assessment"]
    assert ws.cell(rows[0].row, 4).value == "Yes"
    assert ws.cell(rows[0].row, 5).value == "ACME Bank does."
    headers = [ws.cell(5, c).value for c in range(1, ws.max_column + 1)]
    assert "Review Status (internal)" in headers
    status_col = headers.index("Review Status (internal)") + 1
    assert ws.cell(rows[1].row, status_col).value == "Needs review"
    assert "Run Summary" in wb.sheetnames
