from fastapi.testclient import TestClient

from app.main import app
from app.models import SourceKind, Topic
from tests.test_task import make_task, row_id


def test_points_are_summed_per_topic_and_sheet(client, session):
    ciagi = row_id(session, Topic, "matura-podstawowa", "ciagi")
    probny = row_id(session, SourceKind, "matura-podstawowa", "probny")
    make_task(session, topic_id=ciagi, number=1, max_points=1, review_status="sprawdzone")
    make_task(session, topic_id=ciagi, number=2, max_points=3, review_status="sprawdzone")
    make_task(
        session, topic_id=ciagi, source_kind_id=probny, year=2026, month=3,
        number=1, max_points=2, review_status="sprawdzone",
    )

    data = client.get("/api/analiza/matura-podstawowa").json()

    cells = {(cell["kind"], cell["year"], cell["month"]): cell for cell in data["cells"]}
    assert cells[("maj", 2024, 5)] == {
        "topic_id": ciagi, "kind": "maj", "year": 2024, "month": 5, "tasks": 2, "points": 4,
    }
    assert cells[("probny", 2026, 3)]["points"] == 2


def test_unchecked_tasks_are_left_out(client, session):
    make_task(session, review_status="do-sprawdzenia")

    assert client.get("/api/analiza/matura-podstawowa").json()["cells"] == []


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
