from datetime import UTC, datetime, timedelta

import pytest

from app.models import Homework, Solution, TheoryAnswer
from app.theory import topic_notes
from tests.test_sheets import KEY_2025, sheet  # noqa: F401
from tests.test_task import make_task
from tests.test_tutors import client, link, logged_in, new_code, student, tutor  # noqa: F401

EXAM = "matura-podstawowa"
NOTE = "funkcja-kwadratowa/nierownosci-kwadratowe"


@pytest.fixture
def linked(client, tutor, student):
    link(client, student, new_code(client, tutor))
    return student


@pytest.fixture
def tasks(session):
    return [make_task(session, number=number, review_status="sprawdzone") for number in (1, 2, 3)]


def address(student):
    return f"/api/tutor/students/{student[0].id}/homework"


def assign(client, tutor, student, **body):
    return client.post(address(student), json={"exam": EXAM, **body}, headers=tutor[1])


def homework(client, student):
    return client.get("/api/homework", headers=student[1]).json()


def solve(session, student, task, points, **values):
    fields = {"mode": "cwiczenie", "seconds": 60, **values}
    session.add(Solution(account_id=student[0].id, task_id=task.id, points=points, **fields))
    session.flush()


def test_student_sees_note_with_message_and_deadline(client, tutor, linked):
    response = assign(
        client,
        tutor,
        linked,
        kind="notatka",
        item_key=NOTE,
        message="  Na wtorek ",
        due_at="2027-01-05",
    )

    assert response.status_code == 200
    [item] = homework(client, linked)
    assert item["title"] == dict(topic_notes(EXAM, "funkcja-kwadratowa"))[f"{EXAM}/{NOTE}"].title
    assert item["message"] == "Na wtorek"
    assert item["due_at"] == "2027-01-05"
    assert (item["done"], item["finished"]) == (0, False)
    assert response.json() == [item]


# Dobrze rozwiązanego ćwiczenia nie da się zrobić drugi raz, więc liczą się też starsze.
def test_note_counts_exercises_done_before(client, session, tutor, linked):
    key = f"{EXAM}/{NOTE}"
    note = dict(topic_notes(EXAM, "funkcja-kwadratowa"))[key]
    for number in range(1, len(note.exercises) + 1):
        session.add(
            TheoryAnswer(
                account_id=linked[0].id,
                exercise_key=f"{key}/{number}",
                answer="1",
                correct=True,
                created_at=datetime.now(UTC) - timedelta(days=9),
            )
        )
    session.flush()

    assign(client, tutor, linked, kind="notatka", item_key=NOTE)

    [item] = homework(client, linked)
    assert item["finished"]
    assert item["done"] == item["total"] == len(note.exercises)


def test_topic_counts_different_tasks_since_assignment(
    client, session, tutor, linked, tasks
):
    first, second, third = tasks
    solve(session, linked, third, 1, created_at=datetime.now(UTC) - timedelta(days=1))
    assign(client, tutor, linked, kind="temat", item_key="logarytmy", task_count=2)
    solve(session, linked, first, 0)
    solve(session, linked, first, 1)
    # Zadania z arkusza należą do arkusza, nie do pracy z tematu.
    solve(session, linked, third, 1, mode="arkusz")

    [item] = homework(client, linked)
    assert item["title"] == "Logarytmy"
    assert (item["done"], item["correct"], item["total"], item["finished"]) == (1, 1, 2, False)

    solve(session, linked, second, 0)
    [item] = homework(client, linked)
    assert (item["done"], item["correct"], item["finished"]) == (2, 1, True)


def test_whole_topic_needs_every_task_and_counts_earlier_ones(
    client, session, tutor, linked, tasks
):
    first, second, third = tasks
    solve(session, linked, first, 1, created_at=datetime.now(UTC) - timedelta(days=9))
    assign(client, tutor, linked, kind="temat", item_key="logarytmy")
    solve(session, linked, second, 0)

    [item] = homework(client, linked)
    assert item["whole_topic"]
    assert (item["done"], item["correct"], item["total"], item["finished"]) == (2, 1, 3, False)

    # Ukryte zadanie nie liczy się ani do zrobionych, ani do wszystkich.
    first.review_status = "do-sprawdzenia"
    session.flush()
    [item] = homework(client, linked)
    assert (item["done"], item["total"], item["finished"]) == (1, 2, False)

    solve(session, linked, third, 1)
    assert homework(client, linked)[0]["finished"]


def test_chosen_tasks_show_result_of_each(client, session, tutor, linked, tasks):
    first, second, third = tasks
    chosen = [first.id, third.id]
    assign(client, tutor, linked, kind="zadania", item_key="logarytmy", task_ids=chosen)
    solve(session, linked, first, 0)
    solve(session, linked, second, 1)

    [item] = homework(client, linked)
    assert (item["done"], item["correct"], item["total"], item["finished"]) == (1, 0, 2, False)
    results = {task["id"]: (task["done"], task["correct"]) for task in item["tasks"]}
    assert results == {first.id: (True, False), third.id: (False, False)}


def test_sheet_is_done_after_handing_in(client, tutor, linked, sheet):
    assign(client, tutor, linked, kind="arkusz", item_key=KEY_2025)
    [item] = homework(client, linked)
    assert (item["finished"], item["result"], item["sheet"]["key"]) == (False, None, KEY_2025)

    started = datetime.now(UTC) - timedelta(minutes=30)
    answers = [{"task_id": sheet[0].id, "answer": sheet[0].answer, "seconds": 60}]
    response = client.post(
        f"/api/sheets/{EXAM}/{KEY_2025}",
        json={"started_at": started.isoformat(), "paused_seconds": 0, "answers": answers},
        headers=linked[1],
    )

    assert response.status_code == 200
    [item] = homework(client, linked)
    assert item["finished"]
    assert item["result"] == {"id": response.json()["id"], "points": 1, "max_points": 50}


def test_tutor_sees_marked_answers_and_the_student_not_their_result(client, tutor, linked, sheet):
    path = f"/api/sheets/{EXAM}/{KEY_2025}"
    started = (datetime.now(UTC) - timedelta(minutes=30)).isoformat()
    first, second = sheet[:2]
    assign(client, tutor, linked, kind="arkusz", item_key=KEY_2025)

    def check(attempt_id, task, answer):
        body = {
            "started_at": started,
            "attempt_id": attempt_id,
            "answer": {"task_id": task.id, "answer": answer, "seconds": 60},
        }
        return client.post(f"{path}/sprawdz", json=body, headers=linked[1]).json()["attempt_id"]

    attempt = check(None, first, first.answer)
    body = {
        "started_at": started,
        "attempt_id": attempt,
        "paused_seconds": 0,
        "answers": [{"task_id": second.id, "answers": ["4"], "seconds": 60}],
    }
    client.put(f"{path}/odpowiedzi", json=body, headers=linked[1])

    [item] = client.get(address(linked), headers=tutor[1]).json()
    assert (item["done"], item["correct"], item["total"]) == (2, 1, item["sheet"]["tasks"])
    assert (item["finished"], item["result"]) == (False, None)
    [item] = homework(client, linked)
    assert (item["done"], item["correct"]) == (2, None)

    body = {"started_at": started, "attempt_id": attempt, "paused_seconds": 0, "answers": []}
    client.post(path, json=body, headers=linked[1])
    [item] = homework(client, linked)
    assert (item["finished"], item["result"]["points"], item["total"]) == (True, 1, None)


def test_unfinished_with_nearest_deadline_goes_first(client, tutor, linked):
    note = {"kind": "notatka", "item_key": NOTE}
    assign(client, tutor, linked, **note, message="bez terminu")
    assign(client, tutor, linked, **note, message="później", due_at="2027-02-01")
    assign(client, tutor, linked, **note, message="najpierw", due_at="2027-01-01")

    assert [item["message"] for item in homework(client, linked)] == [
        "najpierw",
        "później",
        "bez terminu",
    ]


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "notatka", "item_key": "funkcja-kwadratowa/nie-ma"},
        {"kind": "notatka", "item_key": "bez-ukosnika"},
        {"kind": "temat", "item_key": "nie-ma", "task_count": 5},
        {"kind": "temat", "item_key": "logarytmy", "task_count": 0},
        {"kind": "temat", "item_key": "logarytmy", "task_count": 4},
        {"kind": "zadania", "item_key": "logarytmy", "task_ids": []},
        {"kind": "zadania", "item_key": "logarytmy", "task_ids": [999999]},
        {"kind": "arkusz", "item_key": "maj-1999-5-2015"},
        {"kind": "plik", "item_key": "cos"},
    ],
)
def test_only_things_from_the_app_can_be_assigned(client, tutor, linked, tasks, body):
    assert assign(client, tutor, linked, **body).status_code in (404, 422)
    assert homework(client, linked) == []


def test_tutor_assigns_and_removes_only_for_own_students(
    client, session, tutor, linked
):
    other_tutor = logged_in(session, "inny@example.com", is_tutor=True)
    note = {"kind": "notatka", "item_key": NOTE}
    [item] = assign(client, tutor, linked, **note).json()

    assert assign(client, other_tutor, linked, **note).status_code == 404
    assert assign(client, linked, linked, **note).status_code == 403
    assert client.get(address(linked), headers=other_tutor[1]).status_code == 404
    url = f"{address(linked)}/{item['id']}"
    assert client.delete(url, headers=other_tutor[1]).status_code == 404
    assert len(homework(client, linked)) == 1

    assert client.delete(url, headers=tutor[1]).json() == []
    assert homework(client, linked) == []


def test_changed_homework_keeps_progress(client, session, tutor, linked, tasks):
    topic = {"exam": EXAM, "kind": "temat", "item_key": "logarytmy"}
    [item] = assign(client, tutor, linked, **topic, task_count=1, message="Na wtorek").json()
    solve(session, linked, tasks[0], 1)
    url = f"{address(linked)}/{item['id']}"
    body = topic | {"task_count": 3, "due_at": "2027-01-12"}

    [changed] = client.put(url, json=body, headers=tutor[1]).json()

    assert homework(client, linked) == [changed]
    assert (changed["id"], changed["created_at"]) == (item["id"], item["created_at"])
    assert (changed["done"], changed["total"], changed["message"]) == (1, 3, None)
    assert changed["due_at"] == "2027-01-12"

    assert client.put(url, json=body | {"task_count": 4}, headers=tutor[1]).status_code == 422
    assert homework(client, linked) == [changed]


def test_only_the_tutor_who_assigned_can_change_homework(client, session, tutor, linked):
    other_tutor = logged_in(session, "inny@example.com", is_tutor=True)
    second = logged_in(session, "drugi@example.com")
    link(client, second, new_code(client, tutor))
    note = {"exam": EXAM, "kind": "notatka", "item_key": NOTE}
    [item] = assign(client, tutor, linked, **note).json()
    body = note | {"message": "Zmienione"}

    url = f"{address(linked)}/{item['id']}"
    assert client.put(url, json=body, headers=other_tutor[1]).status_code == 404
    assert client.put(url, json=body, headers=linked[1]).status_code == 403
    through_second = f"{address(second)}/{item['id']}"
    assert client.put(through_second, json=body, headers=tutor[1]).status_code == 404
    assert homework(client, linked) == [item]


def test_homework_of_another_student_cannot_be_removed_through_own(
    client, session, tutor, linked
):
    second = logged_in(session, "drugi@example.com")
    link(client, second, new_code(client, tutor))
    [item] = assign(client, tutor, linked, kind="notatka", item_key=NOTE).json()

    assert homework(client, second) == []
    url = f"{address(second)}/{item['id']}"
    assert client.delete(url, headers=tutor[1]).status_code == 404
    assert session.get(Homework, item["id"]) is not None


def test_new_tutor_does_not_see_work_from_the_previous_one(
    client, session, tutor, linked
):
    assign(client, tutor, linked, kind="notatka", item_key=NOTE)
    new_tutor = logged_in(session, "nowy@example.com", is_tutor=True)
    link(client, linked, new_code(client, new_tutor))

    assert client.get(address(linked), headers=new_tutor[1]).json() == []
    assert homework(client, linked) == []


def test_homework_needs_login_and_a_tutor(client, student):
    assert client.get("/api/homework").status_code == 401
    assert homework(client, student) == []


def test_menu_knows_whether_the_student_has_a_tutor(client, tutor, student):
    def has_tutor():
        return client.get("/api/profile", headers=student[1]).json()["has_tutor"]

    assert not has_tutor()
    link(client, student, new_code(client, tutor))
    assert has_tutor()


def test_new_homework_is_marked_until_the_student_opens_the_list(client, tutor, linked):
    def marked():
        return client.get("/api/profile", headers=linked[1]).json()["new_homework"]

    def open_list():
        assert client.post("/api/homework/seen", headers=linked[1]).status_code == 204

    assert not marked()
    assign(client, tutor, linked, kind="notatka", item_key=NOTE)
    client.get(address(linked), headers=tutor[1])
    assert marked()
    open_list()
    assert not marked()

    assign(client, tutor, linked, kind="notatka", item_key=NOTE)
    assert marked()
    client.delete("/api/tutor/link", headers=linked[1])
    assert not marked()


def test_tutor_saves_weekly_lesson_and_detaching_forgets_it(client, tutor, linked):
    base = f"/api/tutor/students/{linked[0].id}"
    assert client.get(base, headers=tutor[1]).json()["lesson_weekday"] is None

    assert client.put(f"{base}/lesson", json={"weekday": 1}, headers=tutor[1]).status_code == 204
    assert client.get(base, headers=tutor[1]).json()["lesson_weekday"] == 1
    assert client.put(f"{base}/lesson", json={"weekday": 7}, headers=tutor[1]).status_code == 422

    client.delete("/api/tutor/link", headers=linked[1])
    link(client, linked, new_code(client, tutor))
    assert client.get(base, headers=tutor[1]).json()["lesson_weekday"] is None
