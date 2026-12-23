from datetime import UTC, datetime

from app.models import Solution
# Fikstury: pytest szuka ich w przestrzeni nazw modułu, więc wystarczy import.
from tests.test_practice import COOKIE, account, client  # noqa: F401
from tests.test_sheets import KEY_2025, PANEL, hand_in, sheet  # noqa: F401


def check(client, task, answer, attempt_id=None):
    return client.post(
        f"/api/sheets/matura-podstawowa/{KEY_2025}/sprawdz",
        json={
            "attempt_id": attempt_id,
            "started_at": datetime.now(UTC).isoformat(),
            "answer": {"task_id": task.id, "answer": answer, "seconds": 40},
        },
        headers=COOKIE,
    ).json()["attempt_id"]


def test_started_sheet_shows_done_tasks_until_it_is_handed_in(client, account, sheet):
    attempt_id = check(client, sheet[0], sheet[0].answer)
    client.put(
        f"/api/sheets/matura-podstawowa/{KEY_2025}/odpowiedzi",
        json={
            "attempt_id": attempt_id,
            "started_at": datetime.now(UTC).isoformat(),
            "paused_seconds": 0,
            "answers": [{"task_id": sheet[2].id, "answer": "Z", "seconds": 40}],
        },
        headers=COOKIE,
    )

    [started] = client.get("/api/panel/progress/sheets", headers=PANEL).json()
    solved = client.get(f"/api/panel/progress/sheets/{attempt_id}", headers=PANEL).json()

    assert (started["id"], started["student"]) == (attempt_id, account.email)
    assert (started["done"], started["tasks"]) == (2, 3)
    assert (started["points"], started["done_points"], started["max_points"]) == (1, 48, 50)
    assert [(row["number"], row["answer"], row["points"]) for row in solved] == [
        (3, "Z", 0),
        (1, sheet[0].answer, 1),
    ]

    client.post(
        f"/api/sheets/matura-podstawowa/{KEY_2025}",
        json={
            "attempt_id": attempt_id,
            "started_at": datetime.now(UTC).isoformat(),
            "paused_seconds": 0,
            "answers": [],
        },
        headers=COOKIE,
    )
    assert client.get("/api/panel/progress/sheets", headers=PANEL).json() == []


def test_history_has_sheets_and_practice_of_one_student(client, account, sheet, session):
    hand_in(client, [{"task_id": sheet[0].id, "answer": sheet[0].answer, "seconds": 40}])
    session.add(
        Solution(account_id=account.id, task_id=sheet[1].id, mode="cwiczenie", points=2,
                 open_answer={"answers": ["3"], "checked": "program"})
    )
    session.flush()

    rows = client.get(f"/api/panel/progress/students/{account.id}", headers=PANEL).json()

    assert {(row["mode"], row["number"]) for row in rows} == {("arkusz", 1), ("cwiczenie", 2)}
    assert next(row for row in rows if row["number"] == 2)["answers"] == ["3"]
    assert client.get("/api/panel/progress/students/0", headers=PANEL).status_code == 404


def test_progress_needs_the_panel_password(client, account):
    for path in ("sheets", "sheets/1", f"students/{account.id}"):
        assert client.get(f"/api/panel/progress/{path}", headers=COOKIE).status_code == 401
