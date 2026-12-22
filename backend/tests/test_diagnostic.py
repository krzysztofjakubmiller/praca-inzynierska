import pytest
from sqlalchemy import select

from app.diagnostic import SHEETS
from app.models import SourceKind, Task
from app.profile import EXAMS
from tests.test_task import make_task, row_id

URL = "/api/diagnostic/matura-podstawowa"
ENTRIES = SHEETS["matura-podstawowa"]


@pytest.fixture
def tasks(session):
    return [
        make_task(
            session,
            source_kind_id=row_id(session, SourceKind, "matura-podstawowa", source),
            year=year,
            formula=formula,
            number=number,
            subnumber=subnumber,
            review_status="sprawdzone",
        )
        for source, year, formula, number, subnumber, _ in ENTRIES
    ]


def test_sheet_opens_without_an_account_and_without_the_key(client, tasks):
    del client.headers["Authorization"]
    shown = client.get(URL).json()

    assert [task["id"] for task in shown] == [task.id for task in tasks]
    assert all("answer" not in task for task in shown)


def test_tells_apart_right_wrong_and_unknown(client, tasks):
    answers = ["C", "A", ""] + ["C"] * (len(ENTRIES) - 3)
    results = client.post(URL, json={"answers": answers}).json()

    assert [item["result"] for item in results[:4]] == ["dobrze", "zle", "nie-wiem", "dobrze"]
    assert results[0] == {
        "topic": "logarytmy",
        "result": "dobrze",
        "answer": "C",
        "exam_points": ENTRIES[0][-1],
    }


def test_needs_an_answer_to_every_task(client, tasks):
    assert client.post(URL, json={"answers": ["C"]}).status_code == 422


def test_ignores_the_same_task_from_the_old_formula(client, tasks, session):
    source, year, _, number, subnumber, _ = ENTRIES[0]
    old = make_task(
        session,
        source_kind_id=row_id(session, SourceKind, "matura-podstawowa", source),
        year=year,
        number=number,
        subnumber=subnumber,
        formula=2015,
        review_status="sprawdzone",
    )

    assert old.id not in [task["id"] for task in client.get(URL).json()]


def test_missing_or_unchecked_task_closes_the_sheet(client, tasks, session):
    session.scalar(select(Task).where(Task.id == tasks[0].id)).review_status = "do-sprawdzenia"
    session.flush()

    assert client.get(URL).status_code == 404


def test_every_exam_has_ten_different_tasks():
    assert set(SHEETS) == set(EXAMS)
    for entries in SHEETS.values():
        assert len({entry[:-1] for entry in entries}) == 10


def test_unknown_exam_is_rejected(client):
    assert client.get("/api/diagnostic/nie-ma").status_code == 422
