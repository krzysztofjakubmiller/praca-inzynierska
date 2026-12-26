from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models import ReviewCard, SheetAttempt, Solution
from app.reviews import CARD_FIELDS, update_card
# account i client to fikstury: pytest szuka ich w przestrzeni nazw modułu, więc wystarczy import.
from tests.test_practice import COOKIE, account, client  # noqa: F401
from tests.test_task import make_task

URL = "/api/sheets/matura-podstawowa"


# Zadania: zamknięte, otwarte z wynikiem za 2 pkt, dowód za 2 pkt i zamknięte za resztę punktów.
@pytest.fixture
def tasks(session):
    common = dict(year=2025, month=5, review_status="sprawdzone")
    opened = dict(answer_format="otwarte", choices=None, max_points=2)
    results = [{"expected": "$x = 3$", "kind": "liczba"}]
    return [
        make_task(session, number=1, **common),
        make_task(
            session, number=2, answer="$x = 3$",
            scoring={"results": results, "rules": "2 pkt"}, **opened, **common,
        ),
        make_task(
            session, number=3, answer="dowód",
            scoring={"results": [], "rules": "2 pkt"}, **opened, **common,
        ),
        make_task(session, number=4, max_points=45, **common),
    ]


def hand_in(client, answers):
    started = datetime.now(UTC) - timedelta(minutes=30)
    response = client.post(
        f"{URL}/maj-2025-5-2023",
        json={"started_at": started.isoformat(), "paused_seconds": 0, "answers": answers},
        headers=COOKIE,
    )
    assert response.status_code == 200, response.text
    return response.json()["id"]


def right(task):
    return {"task_id": task.id, "answer": task.answer, "seconds": 60}


def card(session, account, task):
    session.expire_all()
    return session.get(ReviewCard, (account.id, task.id))


def in_reviews(client, attempt_id):
    rows = client.get(f"{URL.rsplit('/', 1)[0]}/attempts/{attempt_id}", headers=COOKIE).json()
    return [row["number"] for row in rows["tasks"] if row["in_reviews"]]


def set_points(client, attempt_id, task, points):
    response = client.put(
        f"/api/sheets/attempts/{attempt_id}/tasks/{task.id}/points",
        json={"points": points},
        headers=COOKIE,
    )
    assert response.status_code == 200, response.text


def rate(client, session, task, rating):
    solution_id = session.scalar(select(Solution.id).where(Solution.task_id == task.id))
    return client.post(
        f"/api/practice/solutions/{solution_id}/rating", json={"rating": rating}, headers=COOKIE
    )


def values(row):
    return [getattr(row, field) for field in (*CARD_FIELDS, "due", "last_review")]


def expected_hard(session, account, task):
    now = datetime.now(UTC)
    row = update_card(session, account.id, task.id, "trudny", now)
    result = (row.stability, row.difficulty)
    session.expunge(row)
    return result


def test_mistakes_and_skipped_tasks_come_back_as_hard(client, account, tasks, session):
    closed, opened, proof, rest = tasks
    hard = expected_hard(session, account, closed)
    wrong = {"task_id": closed.id, "answer": "A" if closed.answer != "A" else "B", "seconds": 9}
    attempt = hand_in(client, [wrong, right(rest)])

    assert in_reviews(client, attempt) == [1, 2, 3]
    row = card(session, account, closed)
    assert (row.stability, row.difficulty) == pytest.approx(hard)
    assert card(session, account, rest) is None


def test_proof_waits_for_a_grade(client, account, tasks, session):
    closed, opened, proof, rest = tasks
    attempt = hand_in(client, [right(closed), {"task_id": proof.id, "seconds": 90}, right(rest)])
    assert in_reviews(client, attempt) == [2]

    set_points(client, attempt, proof, 1)
    assert in_reviews(client, attempt) == [2, 3]
    set_points(client, attempt, proof, 2)
    assert in_reviews(client, attempt) == [2]
    assert card(session, account, proof) is None


def test_points_corrected_to_full_restore_the_earlier_card(client, account, tasks, session):
    opened = tasks[1]
    update_card(session, account.id, opened.id, "latwy", datetime.now(UTC) - timedelta(days=20))
    session.commit()
    before = values(card(session, account, opened))

    attempt = hand_in(client, [{"task_id": opened.id, "answers": ["7"], "seconds": 60}])
    assert values(card(session, account, opened)) != before
    set_points(client, attempt, opened, 2)

    assert values(card(session, account, opened)) == before


def test_student_rating_replaces_the_automatic_one(client, account, tasks, session):
    opened = tasks[1]
    wrong = {"task_id": opened.id, "answers": ["7"], "seconds": 60}
    attempt = hand_in(client, [wrong, right(tasks[3])])
    automatic = card(session, account, opened).stability

    assert rate(client, session, opened, "bardzo-trudny").status_code == 200
    rated = card(session, account, opened)
    # Jak pierwsza ocena, a nie druga po „trudny”.
    fresh = update_card(session, account.id, tasks[3].id, "bardzo-trudny", datetime.now(UTC))
    assert rated.stability < automatic
    assert (rated.stability, rated.difficulty) == pytest.approx((fresh.stability, fresh.difficulty))
    after = values(rated)

    assert rate(client, session, opened, "trudny").status_code == 409
    set_points(client, attempt, opened, 1)
    assert values(card(session, account, opened)) == after


def test_newer_review_of_the_task_keeps_its_card(client, account, tasks, session):
    opened = tasks[1]
    attempt = hand_in(client, [{"task_id": opened.id, "answers": ["7"], "seconds": 60}])
    later = datetime.now(UTC) + timedelta(days=2)
    update_card(session, account.id, opened.id, "sredni", later)
    session.commit()
    before = values(card(session, account, opened))

    for points in (2, 1):
        set_points(client, attempt, opened, points)
        assert values(card(session, account, opened)) == before
    assert rate(client, session, opened, "trudny").status_code == 200
    assert values(card(session, account, opened)) == before


def test_sheets_from_before_the_change_stay_as_they_were(client, account, tasks, session):
    opened = tasks[1]
    attempt = hand_in(client, [right(tasks[0])])
    session.get(SheetAttempt, attempt).review_cards = None
    session.delete(session.get(ReviewCard, (account.id, opened.id)))
    session.commit()

    set_points(client, attempt, opened, 1)

    assert card(session, account, opened) is None
    assert in_reviews(client, attempt) == []
