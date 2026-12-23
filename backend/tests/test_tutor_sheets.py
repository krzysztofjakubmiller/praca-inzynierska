from datetime import UTC, datetime, timedelta

import pytest

from app.models import SheetComposition, SheetVariant
from tests.test_homework import EXAM, assign, homework, linked, tasks  # noqa: F401
from tests.test_tutors import client, link, logged_in, new_code, student, tutor  # noqa: F401

SHEETS = "/api/tutor/sheets"


def add_sheet(client, tutor, task_ids, exam=EXAM):
    body = {"exam": exam, "title": " Logarytmy na piątek ", "task_ids": task_ids}
    return client.post(SHEETS, json=body, headers=tutor[1])


@pytest.fixture
def own_sheet(client, tutor, tasks):
    return add_sheet(client, tutor, [tasks[2].id, tasks[0].id]).json()[0]


def visible(client, person):
    listed = client.get(f"/api/sheets/{EXAM}/sprawdzajace", headers=person[1]).json()
    return [sheet["key"] for sheet in listed]


def hand_in(client, person, key, task):
    started = datetime.now(UTC) - timedelta(minutes=5)
    answers = [{"task_id": task.id, "answer": task.answer, "seconds": 60}]
    return client.post(
        f"/api/sheets/{EXAM}/{key}",
        json={"started_at": started.isoformat(), "paused_seconds": 0, "answers": answers},
        headers=person[1],
    )


def test_sheet_keeps_title_and_order_of_tasks(client, tutor, linked, tasks, own_sheet):
    assert (own_sheet["title"], own_sheet["tasks"]) == ("Logarytmy na piątek", 2)

    sheet = client.get(f"/api/sheets/{EXAM}/{own_sheet['key']}", headers=linked[1]).json()

    assert [(task["id"], task["number"]) for task in sheet["tasks"]] == [
        (tasks[2].id, 1),
        (tasks[0].id, 2),
    ]


def test_only_students_of_the_tutor_get_the_sheet(client, session, tutor, linked, tasks, own_sheet):
    key = own_sheet["key"]
    alone = logged_in(session, "sam@example.com")
    other_tutor = logged_in(session, "inny@example.com", is_tutor=True)
    foreign = logged_in(session, "obcy@example.com")
    link(client, foreign, new_code(client, other_tutor))

    assert visible(client, linked) == visible(client, tutor) == [key]
    for person in (alone, foreign, other_tutor):
        assert visible(client, person) == []
        assert client.get(f"/api/sheets/{EXAM}/{key}", headers=person[1]).status_code == 404
        assert hand_in(client, person, key, tasks[0]).status_code == 404
    assert client.get(SHEETS, headers=other_tutor[1]).json() == []


def test_key_of_own_sheet_only_for_its_tutor(client, session, tutor, linked, tasks, own_sheet):
    path = f"{SHEETS}/{EXAM}/{own_sheet['key']}/answers"
    other_tutor = logged_in(session, "inny@example.com", is_tutor=True)

    assert client.get(path, headers=tutor[1]).json() == [
        {"task_id": task.id, "key": task.answer} for task in (tasks[2], tasks[0])
    ]
    assert client.get(path, headers=other_tutor[1]).status_code == 404
    assert client.get(path, headers=linked[1]).status_code == 403


def test_assigned_sheet_shows_the_result(client, tutor, linked, tasks, own_sheet):
    key = own_sheet["key"]
    assert assign(client, tutor, linked, kind="arkusz", item_key=key).status_code == 200

    attempt = hand_in(client, linked, key, tasks[0]).json()["id"]

    [item] = homework(client, linked)
    assert item["sheet"]["title"] == "Logarytmy na piątek"
    assert item["result"] == {"id": attempt, "points": 1, "max_points": 2}


def test_variant_is_not_the_assigned_sheet(client, session, tutor, linked, tasks, own_sheet):
    assign(client, tutor, linked, kind="arkusz", item_key=own_sheet["key"])
    saved = SheetVariant(
        account_id=linked[0].id, exam=EXAM, sheet_key=own_sheet["key"], params={}
    )
    session.add(saved)
    session.flush()

    assert hand_in(client, linked, f"wariant-{saved.id}", tasks[0]).status_code == 200
    assert homework(client, linked)[0]["result"] is None

    client.delete("/api/tutor/link", headers=linked[1])
    shown = client.get(f"/api/sheets/{EXAM}/wariant-{saved.id}", headers=linked[1])
    assert shown.status_code == 404


def test_student_keeps_results_after_leaving_the_tutor(client, tutor, linked, tasks, own_sheet):
    attempt = hand_in(client, linked, own_sheet["key"], tasks[0]).json()["id"]
    client.delete("/api/tutor/link", headers=linked[1])

    assert visible(client, linked) == []
    assert client.get(f"/api/sheets/attempts/{attempt}", headers=linked[1]).status_code == 200


def test_sheet_is_removed_only_by_its_tutor_and_before_use(
    client, session, tutor, linked, tasks, own_sheet
):
    other_tutor = logged_in(session, "inny@example.com", is_tutor=True)
    url = f"{SHEETS}/{own_sheet['id']}"
    assert client.delete(url, headers=other_tutor[1]).status_code == 404

    hand_in(client, linked, own_sheet["key"], tasks[0])
    assert client.delete(url, headers=tutor[1]).status_code == 409

    unused = add_sheet(client, tutor, [tasks[1].id]).json()[0]
    left = client.delete(f"{SHEETS}/{unused['id']}", headers=tutor[1]).json()
    assert [sheet["id"] for sheet in left] == [own_sheet["id"]]


def test_sheet_needs_a_tutor_and_ready_tasks_of_the_exam(client, session, tutor, linked, tasks):
    first = tasks[0]
    assert add_sheet(client, linked, [first.id]).status_code == 403
    assert add_sheet(client, tutor, []).status_code == 422
    assert add_sheet(client, tutor, [first.id, first.id]).status_code == 422
    assert add_sheet(client, tutor, [first.id], exam="e8").status_code == 422
    first.review_status = "do-sprawdzenia"
    session.flush()
    assert add_sheet(client, tutor, [first.id]).status_code == 422


def test_panel_leaves_out_sheets_of_tutors(client, session, own_sheet):
    panel = {"Authorization": "Bearer haslo-panelu"}
    base = "/api/panel/sheet-compositions"

    assert client.get(base, headers=panel).json() == []
    assert client.get(f"{base}/{own_sheet['id']}", headers=panel).status_code == 404
    assert session.get(SheetComposition, own_sheet["id"]).tutor_id is not None
