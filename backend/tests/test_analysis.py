from fastapi.testclient import TestClient

from app.main import app
from app.models import SourceKind, Topic
from tests.test_task import make_task, row_id


def test_checked_tasks_are_listed(client, session):
    ciagi = row_id(session, Topic, "matura-podstawowa", "ciagi")
    probny = row_id(session, SourceKind, "matura-podstawowa", "probny")
    task = make_task(
        session, topic_id=ciagi, source_kind_id=probny, year=2026, month=3,
        number=7, max_points=2, answer_format="otwarte", choices=None, answer="4",
        review_status="sprawdzone",
    )
    make_task(session, number=8, review_status="sprawdzone")

    tasks = client.get("/api/analiza/matura-podstawowa").json()["tasks"]

    assert {"id": task.id, "topic_id": ciagi, "kind": "probny", "year": 2026, "month": 3,
            "number": 7, "subnumber": None, "points": 2, "closed": False} in tasks
    assert [item["closed"] for item in tasks if item["number"] == 8] == [True]


def test_unchecked_tasks_are_left_out(client, session):
    make_task(session, review_status="do-sprawdzenia")

    assert client.get("/api/analiza/matura-podstawowa").json()["tasks"] == []


def test_year_weights_follow_exam_formula(client, session):
    for year in (2021, 2023, 2025):
        make_task(session, year=year, review_status="sprawdzone")

    weights = client.get("/api/analiza/matura-podstawowa").json()["params"]["year_weights"]

    assert weights == {"2021": 0.5, "2023": 1, "2025": 2}


def test_topics_without_tasks_are_listed(client):
    data = client.get("/api/analiza/matura-podstawowa").json()

    assert len(data["topics"]) == 22
    assert data["params"]["hours"]["ciagi"] == 1.5


def test_exam_without_hours_gets_empty_list(client):
    assert client.get("/api/analiza/e8").json()["params"]["hours"] == {}


def test_unknown_exam(client):
    assert client.get("/api/analiza/fizyka").status_code == 404


def test_works_without_access_password(client):
    open_client = TestClient(app, base_url="https://testserver")

    assert open_client.get("/api/analiza/matura-podstawowa").status_code == 200
