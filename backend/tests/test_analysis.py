from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import Exam, SourceKind, Topic
from tests.test_task import make_task, row_id


def test_tasks_are_listed_with_topic_sheet_and_points(client, session):
    ciagi = row_id(session, Topic, "matura-podstawowa", "ciagi")
    probny = row_id(session, SourceKind, "matura-podstawowa", "probny")
    make_task(
        session, topic_id=ciagi, source_kind_id=probny, year=2026, month=3,
        number=7, max_points=2, answer_format="otwarte", choices=None, answer="4",
        review_status="sprawdzone",
    )

    data = client.get("/api/analiza/matura-podstawowa").json()

    assert data["tasks"] == [
        {"topic_id": ciagi, "kind": "probny", "year": 2026, "month": 3, "points": 2}
    ]
    assert data["params"]["full_points"] == 50


def test_sheets_before_2023_are_left_out(client, session):
    for year in (2022, 2023):
        make_task(session, year=year, review_status="sprawdzone")

    tasks = client.get("/api/analiza/matura-podstawowa").json()["tasks"]

    assert [task["year"] for task in tasks] == [2023]


def test_e8_takes_every_year_with_full_weight(client, session):
    e8 = session.scalar(select(Exam.id).where(Exam.code == "e8"))
    make_task(
        session, exam_id=e8, year=2019, review_status="sprawdzone",
        topic_id=session.scalar(select(Topic.id).where(Topic.exam_id == e8).limit(1)),
        source_kind_id=session.scalar(select(SourceKind.id).where(SourceKind.exam_id == e8).limit(1)),
    )

    data = client.get("/api/analiza/e8").json()

    assert [task["year"] for task in data["tasks"]] == [2019]
    assert data["params"]["full_weight_from"] == 0


def test_topics_without_tasks_are_listed(client):
    data = client.get("/api/analiza/matura-podstawowa").json()

    assert len(data["topics"]) == 22


def test_unknown_exam(client):
    assert client.get("/api/analiza/fizyka").status_code == 404


def test_works_without_access_password(client):
    open_client = TestClient(app, base_url="https://testserver")

    assert open_client.get("/api/analiza/matura-podstawowa").status_code == 200
