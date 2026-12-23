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
