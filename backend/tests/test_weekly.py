import smtplib
from datetime import date, datetime, timedelta

import pytest
from sqlalchemy import select, update

from app import mail, weekly
from app.grading import Reply
from app.models import (
    Account,
    Homework,
    Profile,
    SheetAttempt,
    Solution,
    WeeklyMail,
    WeeklyReport,
)
from app.profile import default_profile
from test_task import make_task
from test_tutors import client, logged_in  # noqa: F401

# Niedziela; podsumowanie obejmuje wtedy dni od 20 do 26 grudnia.
SUNDAY = datetime(2026, 12, 27, 12)
LAST_DAY = date(2026, 12, 26)


@pytest.fixture
def mails(monkeypatch):
    sent = []
    monkeypatch.setattr(
        mail, "send_email", lambda to, subject, text, html=None, sender=None: sent.append((to, text))
    )
    return sent


@pytest.fixture
def student(session):
    account, headers = logged_in(session, "uczen@example.com")
    settings = default_profile().model_dump() | {"exams": ["matura-podstawowa"]}
    session.add(Profile(account_id=account.id, **settings))
    solve(session, account, make_task(session), LAST_DAY)
    return account, headers


def solve(session, account, task, day, points=1):
    session.add(
        Solution(
            account_id=account.id,
            task_id=task.id,
            points=points,
            mode="cwiczenie",
            created_at=datetime(day.year, day.month, day.day, 15).astimezone(),
        )
    )
    session.flush()


def key_from(text):
    return text.split("/tydzien/")[1].split()[0]


def test_mail_goes_once_a_week_to_the_account_address(session, student, mails):
    for hour in (12, 13):
        weekly.send_due(session, SUNDAY.replace(hour=hour), "wszyscy")

    assert [to for to, _ in mails] == ["uczen@example.com"]


def test_next_mail_comes_a_week_later(session, student, mails):
    weekly.send_due(session, SUNDAY, "wszyscy")
    weekly.send_due(session, SUNDAY + timedelta(days=7), "wszyscy")

    assert len(mails) == 2


@pytest.mark.parametrize("moment", [SUNDAY.replace(hour=9), SUNDAY + timedelta(days=1)])
def test_no_mail_before_the_hour_or_on_another_day(session, student, mails, moment):
    weekly.send_due(session, moment, "wszyscy")

    assert mails == []


def test_trial_sends_only_to_administrators(session, student, mails):
    weekly.send_due(session, SUNDAY, "administratorzy")
    assert mails == []

    student[0].is_admin = True
    session.flush()
    weekly.send_due(session, SUNDAY, "administratorzy")
    assert len(mails) == 1


def test_student_turns_the_mail_off(client, session, student, mails):
    client.post("/api/weekly", json={"enabled": False, "weekday": 6}, headers=student[1])

    weekly.send_due(session, SUNDAY, "wszyscy")

    assert mails == []


def test_changed_day_does_not_repeat_the_same_week(client, session, student, mails):
    weekly.send_due(session, SUNDAY, "wszyscy")
    client.post("/api/weekly", json={"enabled": True, "weekday": 2}, headers=student[1])

    weekly.send_due(session, SUNDAY + timedelta(days=3), "wszyscy")
    assert len(mails) == 1

    weekly.send_due(session, SUNDAY + timedelta(days=10), "wszyscy")
    assert len(mails) == 2


def test_failed_mail_is_tried_again(session, student, monkeypatch, mails):
    def broken(*args):
        raise smtplib.SMTPServerDisconnected

    with monkeypatch.context() as patch:
        patch.setattr(mail, "send_email", broken)
        weekly.send_due(session, SUNDAY, "wszyscy")
    assert session.scalars(select(WeeklyReport)).all() == []

    weekly.send_due(session, SUNDAY, "wszyscy")
    assert len(mails) == 1


def test_mail_stops_after_three_weeks_without_a_task(session, student, mails):
    weekly.send_due(session, SUNDAY + timedelta(days=14), "wszyscy")
    assert len(mails) == 1
    assert "nie było rozwiązanych zadań" in mails[0][1]

    weekly.send_due(session, SUNDAY + timedelta(days=21), "wszyscy")
    assert len(mails) == 1


def test_other_address_waits_for_confirmation(client, session, student, mails):
    changed = client.post(
        "/api/weekly/email", json={"email": " Rodzic@example.com "}, headers=student[1]
    ).json()
    assert changed["email"] == "uczen@example.com"
    assert changed["new_email"] == "rodzic@example.com"
    to, text = mails.pop()
    assert to == "rodzic@example.com"

    weekly.send_due(session, SUNDAY, "wszyscy")
    assert mails.pop()[0] == "uczen@example.com"

    key = text.split("klucz=")[1].split()[0]
    assert client.post("/api/weekly/confirm", json={"key": key}).json() == {
        "email": "rodzic@example.com"
    }
    weekly.send_due(session, SUNDAY + timedelta(days=7), "wszyscy")
    assert mails.pop()[0] == "rodzic@example.com"
    # Link z potwierdzeniem działa raz.
    assert client.post("/api/weekly/confirm", json={"key": key}).status_code == 404


def test_expired_confirmation_does_nothing(client, session, student, mails):
    client.post("/api/weekly/email", json={"email": "rodzic@example.com"}, headers=student[1])
    settings = session.get(WeeklyMail, student[0].id)
    settings.confirm_expires_at -= weekly.CONFIRM_LENGTH
    session.flush()
    key = mails[0][1].split("klucz=")[1].split()[0]

    assert client.post("/api/weekly/confirm", json={"key": key}).status_code == 404
    assert settings.email is None


def test_account_address_comes_back_without_confirmation(client, session, student, mails):
    session.add(WeeklyMail(account_id=student[0].id, email="rodzic@example.com"))
    session.flush()

    changed = client.post(
        "/api/weekly/email", json={"email": "uczen@example.com"}, headers=student[1]
    ).json()

    assert changed["own_address"] is True
    assert mails == []


@pytest.mark.parametrize(
    ("audience", "is_admin", "running"),
    [
        (None, True, False),
        ("administratorzy", False, False),
        ("administratorzy", True, True),
        ("wszyscy", False, True),
    ],
)
def test_settings_say_whether_mails_are_running(
    client, session, student, monkeypatch, audience, is_admin, running
):
    monkeypatch.delenv("WEEKLY_MAIL", raising=False)
    if audience:
        monkeypatch.setenv("WEEKLY_MAIL", audience)
    student[0].is_admin = is_admin
    session.flush()

    assert client.get("/api/weekly", headers=student[1]).json()["running"] is running


def test_weekly_mail_has_its_own_sender(session, student, monkeypatch):
    senders = []
    monkeypatch.setattr(mail, "send_email", lambda *args: senders.append(args[-1]))

    weekly.send_due(session, SUNDAY, "wszyscy")

    assert senders == [mail.WEEKLY_SENDER]
    assert mail.WEEKLY_SENDER != mail.SENDER


def test_wrong_address_is_refused(client, student, mails):
    response = client.post("/api/weekly/email", json={"email": "rodzic"}, headers=student[1])

    assert response.status_code == 422
    assert mails == []


def test_link_opens_one_week_and_turns_mails_off_without_login(client, session, student, mails):
    weekly.send_due(session, SUNDAY, "wszyscy")
    key = key_from(mails[0][1])

    report = client.get(f"/api/weekly/reports/{key}").json()
    assert report["last_day"] == "2026-12-26"
    assert report["days"] == [0, 0, 0, 0, 0, 0, 1]
    assert "email" not in report

    assert client.post(f"/api/weekly/reports/{key}/off").status_code == 204
    assert client.get("/api/weekly", headers=student[1]).json()["enabled"] is False


def test_report_needs_the_key_from_the_mail(client, session, student, mails):
    weekly.send_due(session, SUNDAY, "wszyscy")
    report = session.scalar(select(WeeklyReport))

    for guess in (str(report.id), report.key_hash):
        assert client.get(f"/api/weekly/reports/{guess}").status_code == 404
        assert client.post(f"/api/weekly/reports/{guess}/off").status_code == 404
    assert client.get("/api/weekly").status_code == 401


def test_numbers_of_the_week(session, student):
    account = student[0]
    weak = [
        make_task(session, number=number, review_status="sprawdzone") for number in (11, 12, 13)
    ]
    for task in weak:
        solve(session, account, task, LAST_DAY - timedelta(days=2), points=0)
    solve(session, account, weak[0], LAST_DAY - timedelta(days=7))

    numbers = weekly.collect(session, account, LAST_DAY)

    assert numbers["first_day"] == "2026-12-20"
    assert numbers["days"] == [0, 0, 0, 0, 3, 0, 1]
    assert (numbers["tasks"], numbers["previous_tasks"]) == (4, 1)
    assert numbers["practised"] == [{"name": "Logarytmy", "tasks": 4, "percent": 25}]
    assert numbers["to_practise"] == [{"name": "Logarytmy", "tasks": 5, "percent": 40}]


def test_corrected_points_count_in_the_report(session, student):
    account = student[0]
    tasks = [
        make_task(session, number=number, review_status="sprawdzone") for number in (11, 12, 13)
    ]
    attempt = SheetAttempt(
        account_id=account.id,
        exam_id=tasks[0].exam_id,
        source_kind_id=tasks[0].source_kind_id,
        year=2025,
        month=5,
        formula=2023,
        minutes=180,
        started_at=datetime(2026, 12, 24, 10).astimezone(),
        paused_seconds=0,
        manual_points={str(task.id): {"uczen": 1} for task in tasks},
    )
    session.add(attempt)
    session.flush()
    for task in tasks:
        solve(session, account, task, LAST_DAY, points=0)
    session.execute(
        update(Solution)
        .where(Solution.task_id.in_([task.id for task in tasks]))
        .values(sheet_attempt_id=attempt.id)
    )

    numbers = weekly.collect(session, account, LAST_DAY)

    assert numbers["practised"] == [{"name": "Logarytmy", "tasks": 4, "percent": 100}]
    assert numbers["to_practise"] == []


def test_homework_in_the_report(session, student):
    tutor = Account(email="korepetytor@example.com", is_tutor=True)
    session.add(tutor)
    session.flush()
    student[0].tutor_id = tutor.id
    session.add(
        Homework(
            account_id=student[0].id,
            tutor_id=tutor.id,
            exam="matura-podstawowa",
            kind="temat",
            item_key="logarytmy",
            task_count=5,
            due_at=date(2026, 12, 29),
        )
    )
    session.flush()

    [work] = weekly.collect(session, student[0], LAST_DAY)["homework"]

    assert (work["title"], work["total"], work["due_at"]) == ("Logarytmy", 5, "2026-12-29")
    assert "correct" not in work


def reply(summary, tip="Można pochwalić za systematyczność."):
    return Reply(
        text="", model="model", failed=[], input_tokens=1, output_tokens=1, cost=0.001,
        seconds=1, data={"summary": summary, "tip": tip},
    )


@pytest.mark.parametrize(
    ("summary", "kept"), [("Dobrze idą logarytmy.", True), ("Udało się zrobić 99.", False)]
)
def test_description_with_a_number_from_nowhere_is_dropped(
    session, student, mails, monkeypatch, summary, kept
):
    monkeypatch.setattr(weekly, "ask", lambda *args, **options: reply(summary))

    weekly.send_due(session, SUNDAY, "wszyscy")

    assert (summary in mails[0][1]) is kept


def test_model_does_not_get_the_name_or_address(session, student, mails, monkeypatch):
    student[0].name = "Aleksandra"
    session.flush()
    asked = []

    def fake(system, messages, **options):
        asked.append(messages[0]["content"])
        return reply("Dobry tydzień.")

    monkeypatch.setattr(weekly, "ask", fake)
    weekly.send_due(session, SUNDAY, "wszyscy")

    assert "Aleksandra" not in asked[0] and "example.com" not in asked[0]


def test_administrator_sees_all_weeks_and_deleted_account_takes_them(
    client, session, student, mails
):
    for week in range(2):
        weekly.send_due(session, SUNDAY + timedelta(days=7 * week), "wszyscy")
    panel = {"Authorization": "Bearer haslo-panelu"}

    weeks = client.get(f"/api/panel/accounts/{student[0].id}", headers=panel).json()["weeks"]
    assert [week["last_day"] for week in weeks] == ["2027-01-02", "2026-12-26"]

    client.post("/api/account/delete", json={"email": "uczen@example.com"}, headers=student[1])
    assert session.scalars(select(WeeklyReport)).all() == []


@pytest.fixture
def admin(session):
    account, headers = logged_in(session, "wlasciciel@example.com")
    account.is_admin = True
    session.flush()
    return account, headers | {"Authorization": "Bearer haslo-panelu"}


def test_trial_goes_only_to_the_administrator(client, session, student, admin, mails):
    session.add(WeeklyMail(account_id=student[0].id, email="rodzic@example.com"))
    solve(session, student[0], make_task(session, number=20), date.today() - timedelta(days=2))

    response = client.post(f"/api/panel/weekly/{student[0].id}/trial", headers=admin[1])

    assert response.json() == {"email": "wlasciciel@example.com"}
    assert [to for to, _ in mails] == ["wlasciciel@example.com"]
    report = client.get(f"/api/weekly/reports/{key_from(mails[0][1])}").json()
    assert (report["trial"], report["tasks"]) == (True, 1)


def test_trial_does_not_take_the_place_of_the_real_week(client, session, student, admin, mails):
    address = f"/api/panel/weekly/{student[0].id}/trial"
    client.post(address, headers=admin[1])
    client.post(address, headers=admin[1])
    trials = session.scalars(select(WeeklyReport)).all()
    assert len(trials) == 2
    for trial in trials:
        trial.last_day = LAST_DAY
    session.flush()
    mails.clear()

    weekly.send_due(session, SUNDAY, "wszyscy")

    assert [to for to, _ in mails] == ["uczen@example.com"]
    data = client.get(f"/api/panel/accounts/{student[0].id}", headers=admin[1]).json()
    assert len(data["weeks"]) == 1


def test_button_in_the_trial_does_not_turn_the_student_off(client, student, admin, mails):
    client.post(f"/api/panel/weekly/{student[0].id}/trial", headers=admin[1])

    client.post(f"/api/weekly/reports/{key_from(mails[0][1])}/off")

    assert client.get("/api/weekly", headers=student[1]).json()["enabled"] is True


def test_only_an_administrator_sends_a_trial(client, session, student, admin, mails):
    address = f"/api/panel/weekly/{student[0].id}/trial"
    without_password = {"Cookie": admin[1]["Cookie"]}
    with_password = student[1] | {"Authorization": "Bearer haslo-panelu"}

    assert client.post(address, headers=without_password).status_code == 401
    assert client.post(address, headers=with_password).status_code == 403
    # Bez żadnego administratora panel wpuszcza samym hasłem, ale próby i tak nie wyśle.
    admin[0].is_admin = False
    session.flush()
    assert client.post(address, headers=with_password).status_code == 403
    assert mails == []


def test_failed_trial_leaves_nothing(client, session, student, admin, monkeypatch):
    def broken(*args):
        raise smtplib.SMTPServerDisconnected

    monkeypatch.setattr(mail, "send_email", broken)

    response = client.post(f"/api/panel/weekly/{student[0].id}/trial", headers=admin[1])

    assert response.status_code == 502
    assert session.scalars(select(WeeklyReport)).all() == []


@pytest.mark.parametrize(
    ("days", "text"),
    [
        ([0, 0, 0, 0, 0, 0, 70], "nauka była w jednym dniu"),
        ([0, 35, 0, 0, 0, 0, 35], "nauka była w dwóch dniach"),
        ([1, 1, 1, 0, 0, 0, 0], "nauka była przez kilka dni"),
        ([1, 1, 1, 1, 1, 1, 0], "nauka była prawie codziennie"),
        ([1, 1, 1, 1, 1, 1, 1], "nauka była codziennie"),
    ],
)
def test_opening_matches_the_number_of_days(days, text):
    numbers = {"days": days, "tasks": sum(days), "previous_tasks": 0}

    assert weekly.opening(numbers) == f"W tym tygodniu {text}."


def test_week_name_with_two_months():
    assert weekly.week_name(date(2026, 12, 20)) == "20–26 grudnia"
    assert weekly.week_name(date(2026, 12, 28)) == "28 grudnia–3 stycznia"
