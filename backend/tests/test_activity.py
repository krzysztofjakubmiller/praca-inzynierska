from datetime import UTC, date, datetime

import pytest
from sqlalchemy import func, select

from app.accounts import record_visit
from app.activity import activity, visits
from app.models import Solution, Visit
from tests.test_task import make_task
from tests.test_tutors import link, logged_in, new_code

PANEL = {"Authorization": "Bearer haslo-panelu"}
DAY = date(2026, 12, 22)


# 22 grudnia w Polsce jest godzina później niż w UTC.
def moment(hour, minute):
    return datetime(2026, 12, 22, hour - 1, minute, tzinfo=UTC)


@pytest.fixture
def student(session):
    return logged_in(session, "uczen@example.com")


def solve(session, account, task, at, points):
    session.add(
        Solution(
            account_id=account.id,
            task_id=task.id,
            mode="cwiczenie",
            points=points,
            created_at=at,
        )
    )
    session.flush()


def test_a_request_saves_one_visit_for_ten_minutes(client, session, student):
    for _ in range(2):
        client.get("/api/tutor/link", headers=student[1])

    assert session.scalar(select(func.count()).select_from(Visit)) == 1


def test_visits_join_slots_with_short_breaks():
    slots = [datetime(2026, 12, 22, 16, minute) for minute in (0, 10, 40)]
    later = datetime(2026, 12, 22, 20, 0)

    assert visits([later, *slots], {slots[2]: 3, later: 1}) == [
        {"start": "16:00", "end": "16:50", "tasks": 3},
        {"start": "20:00", "end": "20:10", "tasks": 1},
    ]


def test_activity_shows_when_and_how_many_tasks_in_the_chosen_days(session, student):
    account, _ = student
    task = make_task(session, number=1, review_status="sprawdzone")
    record_visit(session, account.id, moment(16, 3))
    solve(session, account, task, moment(16, 12), task.max_points)
    solve(session, account, task, moment(16, 14), 0)
    record_visit(session, account.id, datetime(2026, 12, 24, 10, 0, tzinfo=UTC))

    [row] = activity(session, [account], DAY, DAY)

    assert row["last_seen"] == datetime(2026, 12, 24, 10, 0, tzinfo=UTC)
    assert (row["tasks"], row["correct"], row["minutes"]) == (2, 1, 20)
    assert row["days"] == [
        {
            "day": "2026-12-22",
            "minutes": 20,
            "tasks": 2,
            "correct": 1,
            "visits": [{"start": "16:00", "end": "16:20", "tasks": 2}],
        }
    ]


def test_panel_lists_everyone_and_the_tutor_only_own_students(client, session, student):
    tutor = logged_in(session, "korepetytor@example.com", is_tutor=True)
    logged_in(session, "obcy@example.com")
    link(client, student, new_code(client, tutor))
    days = "?first=2026-12-22&last=2026-12-24"

    everyone = client.get(f"/api/panel/activity{days}", headers=PANEL).json()
    mine = client.get(f"/api/tutor/activity{days}", headers=tutor[1]).json()

    assert len(everyone) == 3
    assert [row["label"] for row in mine] == ["uczen@example.com"]
    assert client.get(f"/api/tutor/activity{days}", headers=student[1]).status_code == 403


def test_dates_in_the_wrong_order_are_refused(client):
    response = client.get("/api/panel/activity?first=2026-12-24&last=2026-12-22", headers=PANEL)

    assert response.status_code == 422
