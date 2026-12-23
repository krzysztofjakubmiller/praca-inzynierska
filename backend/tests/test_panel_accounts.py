import json
from datetime import UTC, datetime, timedelta

from app.models import AiRequest, Solution, TheoryAnswer

# Fikstury: pytest szuka ich w przestrzeni nazw modułu, więc wystarczy import.
from tests.test_practice import COOKIE, account, client, task  # noqa: F401

PANEL = {"Authorization": "Bearer haslo-panelu"}


def ask(session, account, task, kind, cost, **changes):
    fields = {
        "account_id": account.id,
        "task_id": task.id,
        "kind": kind,
        "reply": "Odpowiedź.",
        "model": "model",
        "failed_models": [],
        "prompt_version": 1,
        "input_tokens": 100,
        "output_tokens": 10,
        "cost": cost,
        "seconds": 1,
    }
    session.add(AiRequest(**fields | changes))
    session.flush()


def test_account_shows_ai_cost_and_work(client, account, task, session):
    long_ago = datetime.now(UTC) - timedelta(days=40)
    ask(session, account, task, "pytanie", 0.002, feedback="pomoglo")
    ask(session, account, task, "pytanie", 0.004, created_at=long_ago)
    ask(session, account, task, "ocena", None)
    session.add_all(
        [
            Solution(account_id=account.id, task_id=task.id, mode="cwiczenie", points=points)
            for points in (0, task.max_points)
        ]
    )
    session.add(
        TheoryAnswer(account_id=account.id, exercise_key="a/b/1", answer="2", correct=True)
    )
    session.flush()

    [row] = client.get("/api/panel/accounts", headers=PANEL).json()

    assert row["label"] == account.email
    assert round(row["ai_cost"], 6) == 0.006
    assert round(row["ai_recent_cost"], 6) == 0.002
    assert (row["ai_questions"], row["ai_grades"], row["ai_good_feedback"]) == (2, 1, 1)
    assert (row["solutions"], row["tasks"]) == (2, 1)
    assert (row["points"], row["max_points"]) == (task.max_points, 2 * task.max_points)
    assert (row["exercises"], row["exercises_correct"]) == (1, 1)
    assert row["last_active"]


def test_account_without_any_work_is_on_the_list(client, account):
    [row] = client.get("/api/panel/accounts", headers=PANEL).json()

    assert (row["ai_cost"], row["solutions"], row["sheets_started"]) == (0, 0, 0)
    assert row["exams"] == []


def test_accounts_are_only_for_the_panel(client, account):
    assert client.get("/api/panel/accounts", headers=COOKIE).status_code == 401


def test_account_data_lists_every_request_and_groups_costs(client, account, task, session):
    grade = {"points": 2, "explanation": "Brakuje wniosku.", "reading": "x=2", "readable": True}
    ask(session, account, task, "pytanie", 0.002, text="Jak zacząć?", reply="Od delty.")
    ask(session, account, task, "pytanie", 0.004)
    ask(session, account, task, "ocena", 0.001, reply=json.dumps(grade), image=b"x")
    session.add(
        Solution(account_id=account.id, task_id=task.id, mode="cwiczenie", points=task.max_points)
    )
    session.flush()

    data = client.get(f"/api/panel/accounts/{account.id}", headers=PANEL).json()

    assert data["summary"]["ai_questions"] == 2
    assert [(row["kind"], row["requests"]) for row in data["kinds"]] == [("pytanie", 2), ("ocena", 1)]
    assert data["kinds"][0]["input_tokens"] == 200
    [day] = data["days"]
    assert (day["requests"], day["solutions"], round(day["cost"], 6)) == (3, 1, 0.007)
    graded, _, asked = data["requests"]
    assert (graded["reply"], graded["photo"]) == ("Punkty: 2. Brakuje wniosku.", True)
    assert (asked["text"], asked["reply"], asked["task"]["id"]) == ("Jak zacząć?", "Od delty.", task.id)
    assert len(data["solutions"]) == 1
    assert client.get("/api/panel/accounts/0", headers=PANEL).status_code == 404

    everyone = client.get("/api/panel/accounts/usage", headers=PANEL).json()
    assert everyone == {"kinds": data["kinds"], "days": data["days"]}
