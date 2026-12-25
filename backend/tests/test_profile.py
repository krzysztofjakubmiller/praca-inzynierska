from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select

from app.accounts import token_hash
from app.models import Account, LoginSession, Profile, ReviewCard, SheetAttempt, Solution
from app.profile import HISTORY_DAYS, REVIEW_DAYS, default_exam_year, exam_date
from tests.test_task import make_task

KEY = "klucz-sesji-testowej"


# Profil jest za hasłem do aplikacji, a klient z conftest domyślnie wysyła hasło panelu.
@pytest.fixture
def client(client):
    del client.headers["Authorization"]
    return client


# Konto i sesja prosto w bazie: tu liczy się tylko to, że ktoś jest zalogowany.
@pytest.fixture
def account(session):
    account = Account(email="ola@example.com", password_hash="skrot")
    session.add(account)
    session.flush()
    session.add(
        LoginSession(
            token_hash=token_hash(KEY),
            account_id=account.id,
            expires_at=datetime.now(UTC) + timedelta(days=14),
        )
    )
    session.flush()
    return account


def get_profile(client):
    return client.get("/api/profile", headers={"Cookie": f"session={KEY}"})


def put_profile(client, **changes):
    profile = {
        "exams": ["matura-podstawowa", "matura-rozszerzona"],
        "exam_year": default_exam_year(date.today()),
        "target_percent": 80,
        "theme": "dark",
        "dark_shade": "black",
        "daily_reviews": "duzo",
        "learning_difficulties": "brak",
    } | changes
    return client.put("/api/profile", json=profile, headers={"Cookie": f"session={KEY}"})


def test_profile_requires_login(client):
    response = client.get("/api/profile")

    assert response.status_code == 401
    assert response.json()["detail"] == ["Nie zalogowano."]


def test_new_account_gets_the_default_profile(client, account):
    year = default_exam_year(date.today())

    response = get_profile(client)

    assert response.status_code == 200
    assert response.json() == {
        "is_admin": False,
        "is_tutor": False,
        "has_tutor": False,
        "new_homework": False,
        "exams": [],
        "exam_year": year,
        "target_percent": None,
        "theme": "light",
        "dark_shade": "navy",
        "daily_reviews": "srednio",
        "learning_difficulties": "brak",
        "just_pass": False,
        "exam_years": [year, year + 1, year + 2],
        "exam_dates": {
            "matura-podstawowa": exam_date(year, "matura-podstawowa").isoformat(),
            "matura-rozszerzona": exam_date(year, "matura-rozszerzona").isoformat(),
            "e8": exam_date(year, "e8").isoformat(),
        },
        "daily_review_limit": 20,
    }


def test_reading_the_profile_does_not_create_a_row(client, session, account):
    get_profile(client)

    assert session.get(Profile, account.id) is None


def test_saved_profile_comes_back(client, account):
    saved = put_profile(client)
    read = get_profile(client)

    assert saved.status_code == 200
    assert read.json() == saved.json()
    assert read.json()["exams"] == ["matura-podstawowa", "matura-rozszerzona"]
    assert read.json()["target_percent"] == 80
    assert read.json()["theme"] == "dark"
    assert read.json()["dark_shade"] == "black"
    assert read.json()["daily_reviews"] == "duzo"


def test_saving_again_overwrites_the_profile(client, session, account):
    put_profile(client)
    put_profile(client, theme="light", target_percent=None)

    profiles = session.scalars(select(Profile)).all()
    assert len(profiles) == 1
    assert profiles[0].theme == "light"
    assert profiles[0].target_percent is None


def test_profile_lists_all_problems_at_once(client, account):
    response = put_profile(
        client,
        exams=["matura"],
        exam_year=1999,
        target_percent=0,
        theme="niebieski",
        dark_shade="granatowy",
        daily_reviews="bardzo-duzo",
        learning_difficulties="wszystko",
    )

    assert response.status_code == 422
    assert len(response.json()["detail"]) == 7


def test_target_above_100_is_rejected(client, account):
    response = put_profile(client, target_percent=101)

    assert response.status_code == 422
    assert response.json()["detail"] == ["Cel podaj w procentach, od 1 do 100."]


def test_profile_is_removed_with_the_account(client, session, account):
    put_profile(client)

    session.delete(account)
    session.flush()

    assert session.scalars(select(Profile)).all() == []


def test_exam_dates_come_from_the_cke_schedule():
    assert exam_date(2027, "matura-podstawowa") == date(2027, 5, 5)
    assert exam_date(2027, "matura-rozszerzona") == date(2027, 5, 11)
    assert exam_date(2027, "e8") == date(2027, 5, 11)


@pytest.mark.parametrize(
    "exams",
    [["e8"], ["matura-podstawowa"], ["matura-rozszerzona"], []],
)
def test_student_chooses_exams(client, account, exams):
    response = put_profile(client, exams=exams)

    assert response.status_code == 200
    assert get_profile(client).json()["exams"] == exams


def test_eighth_grade_exam_does_not_go_with_a_matura(client, account):
    response = put_profile(client, exams=["e8", "matura-podstawowa"])

    assert response.status_code == 422
    assert response.json()["detail"] == ["Egzaminu ósmoklasisty nie da się połączyć z maturą."]


def test_admin_has_every_exam_without_choosing(client, account):
    account.is_admin = True

    assert get_profile(client).json()["exams"] == ["matura-podstawowa", "matura-rozszerzona", "e8"]
    response = put_profile(client, exams=["matura-podstawowa", "matura-rozszerzona", "e8"])
    assert response.status_code == 200
    assert response.json()["exams"] == ["matura-podstawowa", "matura-rozszerzona", "e8"]


def test_the_same_exam_twice_is_rejected(client, account):
    assert put_profile(client, exams=["e8", "e8"]).status_code == 422


def test_missing_exam_date_falls_back_to_the_third_of_may():
    assert exam_date(2031, "matura-podstawowa") == date(2031, 5, 3)


@pytest.mark.parametrize(
    ("today", "year"),
    [(date(2026, 10, 16), 2027), (date(2027, 5, 31), 2027), (date(2027, 6, 1), 2028)],
)
def test_default_exam_year_is_the_next_matura(today, year):
    assert default_exam_year(today) == year


def test_just_pass_is_saved_and_off_without_the_field(client, account):
    assert put_profile(client, just_pass=True).json()["just_pass"] is True
    assert get_profile(client).json()["just_pass"] is True

    assert put_profile(client).json()["just_pass"] is False


def test_learning_difficulties_are_saved(client, account):
    assert put_profile(client, learning_difficulties="dyskalkulia").status_code == 200

    read = client.get("/api/profile", headers={"Cookie": f"session={KEY}"})

    assert read.json()["learning_difficulties"] == "dyskalkulia"


def get_stats(client):
    return client.get("/api/profile/stats/matura-podstawowa", headers={"Cookie": f"session={KEY}"})


def test_stats_count_days_score_and_reviews(client, account, session):
    now = datetime.now(UTC)
    tasks = [make_task(session, number=n, review_status="sprawdzone") for n in (1, 2, 3)]
    for task, points, ago in ((tasks[0], 1, 0), (tasks[1], 0, 0), (tasks[2], 1, 3)):
        session.add(
            Solution(
                account_id=account.id,
                task_id=task.id,
                mode="cwiczenie",
                points=points,
                created_at=now - timedelta(days=ago),
            )
        )
    for task, days in ((tasks[0], -2), (tasks[1], 3), (tasks[2], 20)):
        session.add(
            ReviewCard(
                account_id=account.id,
                task_id=task.id,
                state="powtorka",
                due=now + timedelta(days=days),
            )
        )
    session.flush()

    stats = get_stats(client).json()

    assert len(stats["days"]) == HISTORY_DAYS
    assert stats["days"][-1] == 2
    assert stats["days"][-4] == 1
    assert stats["recent_score"] == pytest.approx(2 / 3)
    assert len(stats["reviews_ahead"]) == REVIEW_DAYS
    assert stats["reviews_ahead"][0] == 1
    assert stats["reviews_ahead"][3] == 1
    assert sum(stats["reviews_ahead"]) == 2
    assert stats["overdue"] == 1


def test_stats_and_badges_use_points_corrected_on_a_sheet(client, account, session):
    task = make_task(session, number=1, review_status="sprawdzone")
    attempt = SheetAttempt(
        account_id=account.id,
        exam_id=task.exam_id,
        source_kind_id=task.source_kind_id,
        year=task.year,
        month=task.month,
        formula=task.formula,
        minutes=180,
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
        paused_seconds=0,
        manual_points={str(task.id): {"uczen": task.max_points}},
    )
    session.add(attempt)
    session.flush()
    session.add(
        Solution(
            account_id=account.id,
            task_id=task.id,
            mode="arkusz",
            points=0,
            sheet_attempt_id=attempt.id,
        )
    )
    session.flush()

    stats = get_stats(client).json()

    assert stats["recent_score"] == 1
    assert stats["badges"]["solved"] is True

    # Zadanie z arkusza było dobre od początku, więc drugie dobre rozwiązanie nie jest poprawą błędu.
    session.add(
        Solution(account_id=account.id, task_id=task.id, mode="cwiczenie", points=task.max_points)
    )
    session.flush()
    assert get_stats(client).json()["badges"]["recovered"] is False


def test_stats_spread_new_tasks_of_a_studied_topic_one_a_day(client, account, session):
    for number in (1, 2, 3):
        make_task(session, number=number, review_status="sprawdzone")
    put_studied(client, account, {"matura-podstawowa": ["logarytmy"]})

    assert get_stats(client).json()["reviews_ahead"][:4] == [1, 1, 1, 0]


def test_stats_without_solutions_have_no_score(client, account):
    stats = get_stats(client).json()

    assert sum(stats["days"]) == 0
    assert stats["recent_score"] is None


PANEL = {"Authorization": "Bearer haslo-panelu"}


def put_studied(client, account, topics):
    return client.put(
        f"/api/panel/students/{account.id}/topics", json={"topics": topics}, headers=PANEL
    )


def test_owner_marks_studied_topics_before_the_student_saves_a_profile(client, account, session):
    response = put_studied(
        client,
        account,
        {"matura-podstawowa": ["logarytmy", "ciagi", "ciagi"], "matura-rozszerzona": []},
    )

    assert response.status_code == 200
    assert session.get(Profile, account.id).studied_topics == {
        "matura-podstawowa": ["ciagi", "logarytmy"]
    }
    assert get_profile(client).json()["exams"] == []
    students = client.get("/api/panel/students", headers=PANEL).json()
    assert students == [
        {
            "id": account.id,
            "label": "ola@example.com",
            "studied_topics": {"matura-podstawowa": ["ciagi", "logarytmy"]},
        }
    ]


def test_unknown_topics_are_rejected(client, account):
    assert put_studied(client, account, {"e8": ["potegi"]}).status_code == 422
    assert put_studied(client, account, {"e8": ["1.5"]}).status_code == 422
    assert put_studied(client, account, {"matura-podstawowa": ["1.3"]}).status_code == 422
    assert put_studied(client, account, {"matura-podstawowa": ["nie-ma"]}).status_code == 422


def test_student_saving_profile_keeps_studied_topics(client, account, session):
    put_studied(client, account, {"matura-podstawowa": ["logarytmy"]})

    put_profile(client, theme="light")

    session.expire_all()
    assert session.get(Profile, account.id).studied_topics == {"matura-podstawowa": ["logarytmy"]}


def test_studied_topics_need_panel_password(client, account):
    response = client.put(f"/api/panel/students/{account.id}/topics", json={"topics": {}})

    assert response.status_code == 401


def test_badge_facts_follow_the_student_history(client, account, session):
    task = make_task(session, number=1, review_status="sprawdzone")

    def add(points):
        session.add(
            Solution(account_id=account.id, task_id=task.id, mode="cwiczenie", points=points)
        )
        session.flush()

    nothing = {"solved": False, "recovered": False, "sheet": False, "reviews": False}
    assert get_stats(client).json()["badges"] == nothing

    add(0)
    assert get_stats(client).json()["badges"] == nothing
    add(task.max_points)
    assert get_stats(client).json()["badges"] == {**nothing, "solved": True, "recovered": True}


def test_correct_answer_before_a_mistake_is_not_a_return(client, account, session):
    task = make_task(session, number=1, review_status="sprawdzone")
    for points in (task.max_points, 0):
        session.add(
            Solution(account_id=account.id, task_id=task.id, mode="cwiczenie", points=points)
        )
        session.flush()
    attempt = SheetAttempt(
        account_id=account.id,
        exam_id=task.exam_id,
        source_kind_id=task.source_kind_id,
        year=2025,
        month=5,
        formula=2023,
        minutes=180,
        started_at=datetime.now(UTC),
        paused_seconds=0,
    )
    session.add(attempt)
    session.add(ReviewCard(account_id=account.id, task_id=task.id, state="powtorka",
                           due=datetime.now(UTC)))
    session.flush()

    facts = {"solved": True, "recovered": False, "sheet": False, "reviews": True}
    assert get_stats(client).json()["badges"] == facts
    attempt.finished_at = datetime.now(UTC)
    session.flush()
    assert get_stats(client).json()["badges"] == {**facts, "sheet": True}
