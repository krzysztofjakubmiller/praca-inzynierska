from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app import sheets
from app.models import Account, SheetAttempt, SheetVariant, Solution, TaskTemplate, Topic
from app.variants import pick_variant, variant_of
# account i client to fikstury: pytest szuka ich w przestrzeni nazw modułu, więc wystarczy import.
from tests.test_practice import COOKIE, account, client  # noqa: F401
from tests.test_task import make_task, row_id
from tests.test_variants import POWERS, powers_template

KEY_2025 = "maj-2025-5-2023"
PANEL = {"Authorization": "Bearer haslo-panelu"}


# Arkusz za 50 pkt: zamknięte za 1 pkt, otwarte za 2 pkt i zamknięte za resztę punktów.
@pytest.fixture
def sheet(session):
    common = dict(year=2025, month=5, review_status="sprawdzone")
    closed = make_task(session, number=1, **common)
    open_task = make_task(
        session,
        number=2,
        answer_format="otwarte",
        choices=None,
        answer="$x = 3$",
        max_points=2,
        scoring={"results": [{"expected": "$x = 3$", "kind": "liczba"}], "rules": "2 pkt"},
        **common,
    )
    rest = make_task(session, number=3, max_points=47, **common)
    return [closed, open_task, rest]


def other_student(session, email):
    other = Account(email=email, password_hash="skrot")
    session.add(other)
    session.flush()
    return other


def hand_in(client, answers, started=None):
    started = started or datetime.now(UTC) - timedelta(minutes=30)
    return client.post(
        f"/api/sheets/matura-podstawowa/{KEY_2025}",
        json={"started_at": started.isoformat(), "paused_seconds": 0, "answers": answers},
        headers=COOKIE,
    )


def test_list_skips_sheets_under_half_points(client, account, sheet, session):
    make_task(session, year=2024, month=5, number=1, max_points=24, review_status="sprawdzone")

    response = client.get("/api/sheets/matura-podstawowa", headers=COOKIE)

    assert response.status_code == 200
    assert [row["key"] for row in response.json()] == [KEY_2025]
    assert response.json()[0]["points"] == 50
    assert response.json()[0]["last"] is None


# Pół arkusza 2024: zadania 1 i 4, bez wyciętych 2 i 3.
def test_half_sheet_has_shorter_time_and_missing_numbers(client, account, session):
    common = dict(year=2024, month=5, review_status="sprawdzone")
    first = make_task(session, number=1, max_points=24, **common)
    make_task(session, number=4, max_points=1, **common)
    key = "maj-2024-5-2023"

    listed = client.get("/api/sheets/matura-podstawowa", headers=COOKIE).json()
    data = client.get(f"/api/sheets/matura-podstawowa/{key}", headers=COOKIE).json()
    attempt_id = client.post(
        f"/api/sheets/matura-podstawowa/{key}",
        json={
            "started_at": datetime.now(UTC).isoformat(),
            "paused_seconds": 0,
            "answers": [{"task_id": first.id, "answer": "C", "seconds": 40}],
        },
        headers=COOKIE,
    ).json()["id"]

    assert [(row["points"], row["full_points"]) for row in listed] == [(25, 50)]
    assert (data["minutes"], data["points"], data["missing"]) == (90, 25, [2, 3])
    assert session.get(SheetAttempt, attempt_id).minutes == 90
    assert client.get("/api/panel/sheets", headers=PANEL).json()[0]["max_points"] == 25


def test_sheet_with_unchecked_task_is_not_full(client, account, sheet, session):
    sheet[2].review_status = "do-sprawdzenia"
    session.flush()

    assert client.get("/api/sheets/matura-podstawowa", headers=COOKIE).json() == []
    response = client.get(f"/api/sheets/matura-podstawowa/{KEY_2025}", headers=COOKIE)
    assert response.status_code == 404


def test_sheet_has_tasks_in_order_without_key(client, account, sheet):
    response = client.get(f"/api/sheets/matura-podstawowa/{KEY_2025}", headers=COOKIE)

    assert response.status_code == 200
    data = response.json()
    assert (data["minutes"], data["missing"]) == (180, [])
    assert [task["number"] for task in data["tasks"]] == [1, 2, 3]
    assert "answer" not in data["tasks"][0]


def test_only_the_owner_gets_the_answer_key(client, account, sheet):
    path = f"/api/panel/sheets/matura-podstawowa/{KEY_2025}/answers"

    response = client.get(path, headers=PANEL)

    assert response.json() == [{"task_id": task.id, "key": task.answer} for task in sheet]
    assert client.get(path, headers=COOKIE).status_code == 401


def test_tasks_from_studied_topics_are_marked(client, account, sheet, session):
    sheet[1].topic_id = row_id(session, Topic, "matura-podstawowa", "ciagi")
    session.flush()
    saved = client.put(
        f"/api/panel/students/{account.id}/topics",
        json={"topics": {"matura-podstawowa": ["logarytmy"]}},
        headers=PANEL,
    )

    data = client.get(f"/api/sheets/matura-podstawowa/{KEY_2025}", headers=COOKIE).json()

    assert saved.status_code == 200
    assert [task["studied"] for task in data["tasks"]] == [True, False, True]


def test_result_marks_tasks_from_studied_topics(client, account, sheet, session):
    sheet[1].topic_id = row_id(session, Topic, "matura-podstawowa", "ciagi")
    session.flush()
    client.put(
        f"/api/panel/students/{account.id}/topics",
        json={"topics": {"matura-podstawowa": ["ciagi"]}},
        headers=PANEL,
    )
    attempt_id = hand_in(client, []).json()["id"]

    result = client.get(f"/api/sheets/attempts/{attempt_id}", headers=COOKIE).json()

    assert [task["studied"] for task in result["tasks"]] == [False, True, False]


def set_points(client, attempt_id, task_id, points):
    return client.put(
        f"/api/sheets/attempts/{attempt_id}/tasks/{task_id}/points",
        json={"points": points},
        headers=COOKIE,
    )


def set_admin_points(client, attempt_id, task_id, points):
    return client.put(
        f"/api/panel/sheets/{attempt_id}/tasks/{task_id}/points",
        json={"points": points},
        headers=PANEL,
    )


def grades(result, index):
    task = result["tasks"][index]
    return task["points"], task["student_points"], task["admin_points"], task["tutor_graded"]


# Zamknięte dobrze (1 pkt), otwarte źle (0 z 2), reszta bez odpowiedzi (0 z 47).
def test_grades_of_open_task_stay_apart_and_admin_wins(client, account, sheet, session):
    closed, open_task, _ = sheet
    attempt_id = hand_in(
        client,
        [
            {"task_id": closed.id, "answer": "C", "seconds": 90},
            {"task_id": open_task.id, "answers": ["5"], "seconds": 400},
        ],
    ).json()["id"]

    by_student = set_points(client, attempt_id, open_task.id, 1).json()
    by_admin = set_admin_points(client, attempt_id, open_task.id, 2).json()
    again_by_student = set_points(client, attempt_id, open_task.id, 0).json()

    assert (by_student["points"], grades(by_student, 1)) == (2, (0, 1, None, False))
    assert (by_admin["points"], grades(by_admin, 1)) == (3, (0, 1, 2, False))
    assert (again_by_student["points"], grades(again_by_student, 1)) == (3, (0, 0, 2, False))
    listed = client.get("/api/sheets/matura-podstawowa", headers=COOKIE).json()
    assert listed[0]["last"]["points"] == 3
    assert client.get("/api/panel/sheets", headers=PANEL).json()[0]["points"] == 3

    cleared = set_admin_points(client, attempt_id, open_task.id, None).json()
    assert (cleared["points"], grades(cleared, 1)) == (1, (0, 0, None, False))


def test_open_task_without_answer_can_get_points(client, account, sheet):
    attempt_id = hand_in(client, []).json()["id"]

    result = set_points(client, attempt_id, sheet[1].id, 2).json()

    assert (result["points"], grades(result, 1)) == (2, (0, 2, None, False))


def test_result_shows_whether_the_tutor_graded(client, account, sheet, session):
    attempt_id = hand_in(
        client, [{"task_id": sheet[1].id, "answers": ["5"], "seconds": 40}]
    ).json()["id"]
    solution = session.scalar(select(Solution).where(Solution.sheet_attempt_id == attempt_id))
    solution.points = 1
    solution.open_answer = solution.open_answer | {"checked": "ai"}
    session.flush()

    result = client.get(f"/api/sheets/attempts/{attempt_id}", headers=COOKIE).json()

    assert grades(result, 1) == (1, None, None, True)


def test_manual_points_only_for_open_tasks_within_range(client, account, sheet, session):
    closed, open_task, _ = sheet
    attempt_id = hand_in(client, [{"task_id": closed.id, "answer": "B", "seconds": 9}]).json()["id"]
    other_task = make_task(session, year=2020, number=1)

    assert set_points(client, attempt_id, closed.id, 1).status_code == 422
    assert set_admin_points(client, attempt_id, closed.id, 1).status_code == 422
    assert set_points(client, attempt_id, open_task.id, 3).status_code == 422
    assert set_points(client, attempt_id, open_task.id, -1).status_code == 422
    assert set_points(client, attempt_id, other_task.id, 1).status_code == 404


def test_only_the_student_sets_student_points(client, account, sheet, session):
    attempt_id = hand_in(client, []).json()["id"]
    session.get(SheetAttempt, attempt_id).account_id = other_student(session, "ewa@example.com").id
    session.flush()

    assert set_points(client, attempt_id, sheet[1].id, 1).status_code == 404
    assert set_admin_points(client, attempt_id, sheet[1].id, 1).status_code == 200


def test_hand_in_scores_answered_tasks_and_saves_times(client, account, sheet, session):
    closed, open_task, rest = sheet

    response = hand_in(
        client,
        [
            {"task_id": closed.id, "answer": "C", "seconds": 90},
            {"task_id": open_task.id, "answers": ["3"], "seconds": 400},
        ],
    )

    assert response.status_code == 200
    attempt = session.get(SheetAttempt, response.json()["id"])
    solutions = session.scalars(
        select(Solution).where(Solution.sheet_attempt_id == attempt.id).order_by(Solution.task_id)
    ).all()
    assert [(s.task_id, s.points, s.seconds, s.mode) for s in solutions] == [
        (closed.id, 1, 90, "arkusz"),
        (open_task.id, 2, 400, "arkusz"),
    ]
    assert attempt.skipped_seconds == {str(rest.id): 0}


def test_empty_answers_give_no_points_and_keep_time(client, account, sheet, session):
    closed, open_task, _ = sheet

    response = hand_in(
        client,
        [
            {"task_id": closed.id, "answer": "", "seconds": 5},
            {"task_id": open_task.id, "answers": [""], "seconds": 5},
        ],
    )

    assert response.status_code == 200
    result = client.get(f"/api/sheets/attempts/{response.json()['id']}", headers=COOKIE).json()
    assert result["points"] == 0
    assert [(task["solution_id"], task["seconds"]) for task in result["tasks"]] == [
        (None, 5),
        (None, 5),
        (None, 0),
    ]
    assert session.scalars(select(Solution)).all() == []


def test_unanswered_task_is_not_done_and_stays_in_practice(client, account, sheet):
    hand_in(client, [{"task_id": sheet[0].id, "answer": "C", "seconds": 30}])

    progress = client.get("/api/practice/progress/matura-podstawowa", headers=COOKIE).json()
    practice = client.get(
        "/api/practice/topic/matura-podstawowa/logarytmy/next", headers=COOKIE
    ).json()

    assert progress["topics"]["logarytmy"]["done"] == 1
    assert practice["left"] == 2


def test_task_from_another_sheet_is_rejected(client, account, sheet, session):
    stranger = make_task(session, year=2024, number=1, review_status="sprawdzone")

    response = hand_in(client, [{"task_id": stranger.id, "answer": "C", "seconds": 5}])

    assert response.status_code == 422


def test_result_has_plan_and_time_used(client, account, sheet):
    closed, _, _ = sheet
    started = datetime.now(UTC) - timedelta(minutes=40)

    attempt_id = hand_in(
        client, [{"task_id": closed.id, "answer": "B", "seconds": 60}], started
    ).json()["id"]
    result = client.get(f"/api/sheets/attempts/{attempt_id}", headers=COOKIE).json()

    assert result["points"] == 0
    assert result["max_points"] == 50
    assert 40 * 60 <= result["used_seconds"] < 41 * 60
    first = result["tasks"][0]
    # 180 minut na 50 pkt to 216 sekund za punkt.
    assert first["plan_seconds"] == 216
    assert first["key"] == "C"
    assert first["answer"] == "B"
    assert first["average_seconds"] is None
    assert first["solved_at"] is not None
    assert first["content"] == closed.content
    assert first["choices"] == closed.choices


def check(client, key, attempt_id=None, **answer):
    return client.post(
        f"/api/sheets/matura-podstawowa/{key}/sprawdz",
        json={
            "started_at": "2026-12-19T10:00:00Z",
            "attempt_id": attempt_id,
            "answer": {"seconds": 5, **answer},
        },
        headers=COOKIE,
    )


def test_task_of_a_cke_sheet_can_be_checked_before_handing_in(client, account, sheet):
    closed = sheet[0]
    path = "/api/sheets/matura-podstawowa"

    checked = check(client, KEY_2025, task_id=closed.id, answer="B").json()

    assert (checked["points"], checked["answer"]) == (0, "C")
    assert client.get(path, headers=COOKIE).json()[0]["last"] is None
    unfinished = client.get(f"{path}/{KEY_2025}/rozpoczete", headers=COOKIE).json()
    assert unfinished["attempt_id"] == checked["attempt_id"]
    handed_in = client.post(
        f"{path}/{KEY_2025}",
        json={
            "started_at": "2026-12-19T10:00:00Z",
            "paused_seconds": 0,
            "attempt_id": checked["attempt_id"],
            "answers": [{"task_id": closed.id, "answer": "C", "seconds": 9}],
        },
        headers=COOKIE,
    ).json()
    result = client.get(f"/api/sheets/attempts/{handed_in['id']}", headers=COOKIE).json()
    assert (result["points"], result["tasks"][0]["answer"]) == (0, "B")


def test_variant_of_a_sheet_checks_its_own_numbers(client, account, sheet, session):
    task = make_task(
        session, year=2024, month=5, number=1, max_points=50, review_status="sprawdzone", **POWERS
    )
    session.add(
        TaskTemplate(
            task_id=task.id, body=powers_template(), read_method="recznie",
            review_status="sprawdzone", check_result={},
        )
    )
    session.flush()
    path = "/api/sheets/matura-podstawowa"
    original = "maj-2024-5-2023"
    key = client.post(f"{path}/{original}/warianty", headers=COOKIE).json()["key"]
    params = session.scalar(select(SheetVariant)).params[str(task.id)]

    checked = check(client, key, task_id=task.id, answer="A").json()

    assert checked["points"] == (50 if checked["answer"] == "A" else 0)
    assert session.scalar(select(Solution)).variant == params
    assert client.get(f"{path}/{key}/rozpoczete", headers=COOKIE).json()["attempt_id"] == (
        checked["attempt_id"]
    )
    # Podejście do wariantu nie należy do oryginału.
    assert client.get(f"{path}/{original}/rozpoczete", headers=COOKIE).json() is None
    mixed = check(client, original, checked["attempt_id"], task_id=task.id, answer="A")
    assert mixed.status_code == 404


def test_average_time_needs_three_other_students(client, account, sheet, session):
    closed = sheet[0]
    for index, seconds in enumerate([60, 120, 180]):
        other = other_student(session, f"uczen{index}@example.com")
        attempt = SheetAttempt(
            account_id=other.id,
            exam_id=closed.exam_id,
            source_kind_id=closed.source_kind_id,
            year=2025,
            month=5,
            formula=2023,
            minutes=180,
            started_at=datetime.now(UTC),
            finished_at=datetime.now(UTC),
            paused_seconds=0,
        )
        session.add(attempt)
        session.flush()
        session.add(
            Solution(
                account_id=other.id,
                task_id=closed.id,
                mode="arkusz",
                points=1,
                sheet_attempt_id=attempt.id,
                seconds=seconds,
            )
        )
        session.flush()
        attempt_id = hand_in(client, [{"task_id": closed.id, "answer": "C", "seconds": 30}]).json()[
            "id"
        ]
        average = client.get(f"/api/sheets/attempts/{attempt_id}", headers=COOKIE).json()[
            "tasks"
        ][0]["average_seconds"]
        assert average == (None if index < 2 else 120)


def test_list_shows_last_result(client, account, sheet):
    closed = sheet[0]
    hand_in(client, [{"task_id": closed.id, "answer": "B", "seconds": 5}])
    last = hand_in(client, [{"task_id": closed.id, "answer": "C", "seconds": 5}]).json()["id"]

    row = client.get("/api/sheets/matura-podstawowa", headers=COOKIE).json()[0]

    assert row["last"] == {"id": last, "points": 1}


def test_solved_sheets_keep_every_attempt(client, account, sheet, session):
    closed = sheet[0]
    first = hand_in(client, [{"task_id": closed.id, "answer": "B", "seconds": 5}]).json()["id"]
    last = hand_in(client, [{"task_id": closed.id, "answer": "C", "seconds": 5}]).json()["id"]
    session.get(SheetAttempt, last).finished_at += timedelta(minutes=1)
    other = other_student(session, "ktos@example.com")

    rows = client.get("/api/sheets/matura-podstawowa/rozwiazane", headers=COOKIE).json()
    elsewhere = client.get("/api/sheets/e8/rozwiazane", headers=COOKIE).json()

    assert [(row["id"], row["points"], row["max_points"]) for row in rows] == [
        (last, 1, 50),
        (first, 0, 50),
    ]
    assert elsewhere == []
    session.get(SheetAttempt, last).account_id = other.id
    session.flush()
    rows = client.get("/api/sheets/matura-podstawowa/rozwiazane", headers=COOKIE).json()
    assert [row["id"] for row in rows] == [first]


def test_someone_elses_result_is_hidden(client, account, sheet, session):
    other = other_student(session, "ktos@example.com")
    attempt = SheetAttempt(
        account_id=other.id,
        exam_id=sheet[0].exam_id,
        source_kind_id=sheet[0].source_kind_id,
        year=2025,
        month=5,
        formula=2023,
        minutes=180,
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
        paused_seconds=0,
    )
    session.add(attempt)
    session.flush()

    response = client.get(f"/api/sheets/attempts/{attempt.id}", headers=COOKIE)

    assert response.status_code == 404


def test_sheet_task_can_be_rated_for_reviews(client, account, sheet, session):
    closed = sheet[0]
    attempt_id = hand_in(client, [{"task_id": closed.id, "answer": "B", "seconds": 5}]).json()["id"]
    solution_id = client.get(f"/api/sheets/attempts/{attempt_id}", headers=COOKIE).json()[
        "tasks"
    ][0]["solution_id"]

    response = client.post(
        f"/api/practice/solutions/{solution_id}/rating",
        json={"rating": "trudny"},
        headers=COOKIE,
    )

    assert response.status_code == 200
    assert session.get(Solution, solution_id).rating == "trudny"



def test_panel_lists_attempts_of_every_student(client, account, sheet, session):
    closed = sheet[0]
    attempt_id = hand_in(client, [{"task_id": closed.id, "answer": "C", "seconds": 40}]).json()[
        "id"
    ]

    rows = client.get("/api/panel/sheets", headers=PANEL).json()
    result = client.get(f"/api/panel/sheets/{attempt_id}", headers=PANEL).json()

    assert [(row["id"], row["student"], row["points"], row["max_points"]) for row in rows] == [
        (attempt_id, "ola@example.com", 1, 50)
    ]
    assert rows[0]["used_seconds"] == 30 * 60
    assert result["student"] == "ola@example.com"
    assert [task["seconds"] for task in result["tasks"]] == [40, 0, 0]


def test_panel_needs_panel_password(client, account, sheet):
    assert client.get("/api/panel/sheets").status_code == 401


# Arkusz sprawdzający z dwóch zadań zamkniętych po 25 pkt, każde z szablonem wariantów.
@pytest.fixture
def check_sheet(session, monkeypatch):
    monkeypatch.setitem(sheets.CHECK_SHEETS, "matura-podstawowa", {1: KEY_2025})
    tasks = []
    for number in (1, 2):
        task = make_task(
            session, year=2025, month=5, number=number, max_points=25,
            review_status="sprawdzone", **POWERS,
        )
        session.add(
            TaskTemplate(
                task_id=task.id, body=powers_template(), read_method="recznie",
                review_status="sprawdzone", check_result={},
            )
        )
        tasks.append(task)
    session.flush()
    return tasks


def test_check_sheet_waits_for_every_checked_template(client, account, check_sheet, session):
    session.get(TaskTemplate, check_sheet[1].id).review_status = "do-sprawdzenia"
    session.flush()

    assert client.get("/api/sheets/matura-podstawowa/sprawdzajace", headers=COOKIE).json() == []
    response = client.get("/api/sheets/matura-podstawowa/sprawdzajacy-1", headers=COOKIE)
    assert response.status_code == 404


def test_check_sheet_shows_a_task_without_variant_as_the_original(
    client, account, check_sheet, session
):
    first, second = check_sheet
    session.get(TaskTemplate, second.id).review_status = "bez-wariantu"
    session.flush()

    listed = client.get("/api/sheets/matura-podstawowa/sprawdzajace", headers=COOKIE).json()
    shown = client.get("/api/sheets/matura-podstawowa/sprawdzajacy-1", headers=COOKIE).json()
    attempt_id = client.post(
        "/api/sheets/matura-podstawowa/sprawdzajacy-1",
        json={
            "started_at": datetime.now(UTC).isoformat(),
            "paused_seconds": 0,
            "answers": [{"task_id": second.id, "answer": second.answer, "seconds": 40}],
        },
        headers=COOKIE,
    ).json()["id"]
    result = client.get(f"/api/sheets/attempts/{attempt_id}", headers=COOKIE).json()

    assert [row["key"] for row in listed] == ["sprawdzajacy-1"]
    assert shown["tasks"][0]["variant"] == pick_variant(session, first, 1)
    assert (shown["tasks"][1]["variant"], shown["tasks"][1]["content"]) == (None, second.content)
    assert result["points"] == 25
    assert [row["variant"] for row in result["tasks"]] == [pick_variant(session, first, 1), None]


def test_check_sheet_has_the_same_variant_for_everyone(client, account, check_sheet, session):
    first, second = check_sheet
    variant = pick_variant(session, first, 1)
    key = variant_of(session, first, variant)["answer"]

    listed = client.get("/api/sheets/matura-podstawowa/sprawdzajace", headers=COOKIE).json()
    shown = client.get("/api/sheets/matura-podstawowa/sprawdzajacy-1", headers=COOKIE).json()
    attempt_id = client.post(
        "/api/sheets/matura-podstawowa/sprawdzajacy-1",
        json={
            "started_at": datetime.now(UTC).isoformat(),
            "paused_seconds": 0,
            "answers": [{"task_id": first.id, "answer": key, "seconds": 40}],
        },
        headers=COOKIE,
    ).json()["id"]
    result = client.get(f"/api/sheets/attempts/{attempt_id}", headers=COOKIE).json()
    cke = client.get("/api/sheets/matura-podstawowa", headers=COOKIE).json()

    assert [(row["key"], row["check"], row["last"]) for row in listed] == [
        ("sprawdzajacy-1", 1, None)
    ]
    assert (shown["check"], shown["tasks"][0]["variant"]) == (1, variant)
    assert session.get(SheetAttempt, attempt_id).check_sheet == 1
    assert session.scalar(select(Solution.variant).where(Solution.task_id == first.id)) == variant
    assert (result["check"], result["points"]) == (1, 25)
    assert result["tasks"][1]["key"] == variant_of(session, second, pick_variant(session, second, 1))["answer"]
    # Konduktor na ekranie wyniku dostaje te same liczby, także przy zadaniu bez odpowiedzi.
    assert [row["variant"] for row in result["tasks"]] == [
        variant,
        pick_variant(session, second, 1),
    ]
    assert cke[0]["last"] is None


def test_check_sheet_key_has_the_numbers_of_its_variant(client, account, check_sheet, session):
    first, second = check_sheet
    session.get(TaskTemplate, second.id).review_status = "bez-wariantu"
    session.flush()

    response = client.get(
        "/api/panel/sheets/matura-podstawowa/sprawdzajacy-1/answers", headers=PANEL
    )

    assert response.json() == [
        {
            "task_id": first.id,
            "key": variant_of(session, first, pick_variant(session, first, 1))["answer"],
        },
        {"task_id": second.id, "key": second.answer},
    ]


# Arkusz CKE z dwóch zadań za 50 pkt: pierwsze z szablonem, drugie zostaje bez wariantu.
@pytest.fixture
def cke_with_variant(session, check_sheet):
    first, second = check_sheet
    session.get(TaskTemplate, second.id).review_status = "bez-wariantu"
    session.flush()
    return first, second


def new_variant(client, key=KEY_2025):
    response = client.post(f"/api/sheets/matura-podstawowa/{key}/warianty", headers=COOKIE)
    assert response.status_code == 200
    return response.json()["key"]


def listed_sheets(client):
    rows = client.get("/api/sheets/matura-podstawowa", headers=COOKIE).json()
    return [(row["key"], row["variant_number"], row["variant_tasks"]) for row in rows]


def test_variant_keeps_order_and_original_tasks(client, account, cke_with_variant, session):
    first, second = cke_with_variant
    key = new_variant(client)
    saved = session.scalar(select(SheetVariant))

    shown = client.get(f"/api/sheets/matura-podstawowa/{key}", headers=COOKIE).json()
    again = client.get(f"/api/sheets/matura-podstawowa/{key}", headers=COOKIE).json()

    assert shown == again
    assert (shown["variant_number"], shown["check"], shown["year"]) == (1, None, 2025)
    assert [task["id"] for task in shown["tasks"]] == [first.id, second.id]
    assert shown["tasks"][0]["variant"] == saved.params[str(first.id)]
    assert (shown["tasks"][1]["variant"], shown["tasks"][1]["content"]) == (None, second.content)


def test_deleting_a_variant_renumbers_the_next_one(client, account, cke_with_variant):
    one, two = new_variant(client), new_variant(client)
    assert listed_sheets(client) == [(KEY_2025, None, 1), (one, 1, 1), (two, 2, 1)]

    response = client.delete(f"/api/sheets/matura-podstawowa/{one}", headers=COOKIE)

    assert response.status_code == 204
    assert listed_sheets(client) == [(KEY_2025, None, 1), (two, 1, 1)]
    assert client.get(f"/api/sheets/matura-podstawowa/{one}", headers=COOKIE).status_code == 404
    assert client.delete(
        f"/api/sheets/matura-podstawowa/{KEY_2025}", headers=COOKIE
    ).status_code == 404


def test_variant_result_is_separate_and_survives_deletion(
    client, account, cke_with_variant, session
):
    first, second = cke_with_variant
    key = new_variant(client)
    params = session.scalar(select(SheetVariant)).params[str(first.id)]
    answer = variant_of(session, first, params)["answer"]
    attempt_id = client.post(
        f"/api/sheets/matura-podstawowa/{key}",
        json={
            "started_at": datetime.now(UTC).isoformat(),
            "paused_seconds": 0,
            "answers": [{"task_id": second.id, "answer": second.answer, "seconds": 40}],
        },
        headers=COOKIE,
    ).json()["id"]

    rows = client.get("/api/sheets/matura-podstawowa", headers=COOKIE).json()
    result = client.get(f"/api/sheets/attempts/{attempt_id}", headers=COOKIE).json()
    client.delete(f"/api/sheets/matura-podstawowa/{key}", headers=COOKIE)
    after = client.get(f"/api/sheets/attempts/{attempt_id}", headers=COOKIE).json()
    solved = client.get("/api/sheets/matura-podstawowa/rozwiazane", headers=COOKIE).json()
    panel = client.get("/api/panel/sheets", headers=PANEL).json()

    assert [row["last"] for row in rows] == [None, {"id": attempt_id, "points": 25}]
    assert (result["key"], result["variant_number"], result["points"]) == (key, 1, 25)
    # Zadanie bez odpowiedzi też ma klucz z liczb, które uczeń widział.
    assert (result["tasks"][0]["key"], result["tasks"][0]["variant"]) == (answer, params)
    assert after == {**result, "variant_number": 0}
    assert panel[0]["variant_number"] == 0
    assert [(row["id"], row["variant_number"]) for row in solved] == [(attempt_id, 0)]


def test_variant_task_returns_to_the_original_when_the_template_changes(
    client, account, cke_with_variant, session
):
    first, _ = cke_with_variant
    key = new_variant(client)
    session.get(TaskTemplate, first.id).review_status = "do-sprawdzenia"
    session.flush()

    shown = client.get(f"/api/sheets/matura-podstawowa/{key}", headers=COOKIE).json()

    assert (shown["tasks"][0]["variant"], shown["tasks"][0]["content"]) == (None, first.content)


def test_variant_can_be_renamed(client, account, cke_with_variant):
    key = new_variant(client)
    path = f"/api/sheets/matura-podstawowa/{key}"

    def rename(name, path=path):
        return client.put(f"{path}/nazwa", json={"name": name}, headers=COOKIE).status_code

    def names():
        listed = client.get("/api/sheets/matura-podstawowa", headers=COOKIE).json()
        shown = client.get(path, headers=COOKIE).json()
        return [row["variant_name"] for row in listed], shown["variant_name"]

    assert rename("  Próba w domu ") == 204
    assert names() == ([None, "Próba w domu"], "Próba w domu")
    assert rename("  ") == 204
    assert names() == ([None, None], None)
    assert rename("x" * 61) == 422
    assert rename("Maj", f"/api/sheets/matura-podstawowa/{KEY_2025}") == 404


def test_variants_point_to_their_sheet(client, account, cke_with_variant):
    new_variant(client)

    rows = client.get("/api/sheets/matura-podstawowa", headers=COOKIE).json()

    assert [row["variant_of"] for row in rows] == [None, KEY_2025]


def test_someone_elses_variant_is_hidden(client, account, cke_with_variant, session):
    other = Account(email="inny@example.com", password_hash="skrot")
    session.add(other)
    session.flush()
    saved = SheetVariant(
        account_id=other.id, exam="matura-podstawowa", sheet_key=KEY_2025, params={}
    )
    session.add(saved)
    session.flush()
    path = f"/api/sheets/matura-podstawowa/wariant-{saved.id}"

    assert client.get(path, headers=COOKIE).status_code == 404
    renamed = client.put(f"{path}/nazwa", json={"name": "Moja"}, headers=COOKIE)
    assert renamed.status_code == 404
    assert client.delete(path, headers=COOKIE).status_code == 404
    assert listed_sheets(client) == [(KEY_2025, None, 1)]


def test_sheet_without_templates_has_no_variant(client, account, sheet):
    response = client.post(
        f"/api/sheets/matura-podstawowa/{KEY_2025}/warianty", headers=COOKIE
    )

    assert response.status_code == 409
    assert listed_sheets(client) == [(KEY_2025, None, 0)]
