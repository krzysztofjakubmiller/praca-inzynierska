import os
import re
import secrets
import threading
import traceback
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime, timedelta
from html import escape

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import mail, sheets
from app.access import require_admin
from app.accounts import (
    current_account,
    email_problems,
    frontend_url,
    normalized,
    send_limited_email,
    token_hash,
)
from app.db import SessionLocal, get_session
from app.grading import GradingUnavailable, ask
from app.homework import homework_list
from app.models import (
    Account,
    Exam,
    Profile,
    SheetAttempt,
    Solution,
    Task,
    Topic,
    WeeklyMail,
    WeeklyReport,
)
from app.profile import CORRECTED_POINTS, polish_day

router = APIRouter(prefix="/api/weekly")
panel_router = APIRouter(prefix="/api/panel/weekly", dependencies=[Depends(require_admin)])

CHECK_EVERY = timedelta(minutes=10)
# Najwcześniejsza godzina wysyłki w wybranym dniu, czasu polskiego.
SEND_FROM_HOUR = 10
CONFIRM_LENGTH = timedelta(days=7)
# Po trzech tygodniach bez żadnego zadania maile przestają przychodzić, aż uczeń wróci do nauki.
SILENT_AFTER = 21
# Tematy do poćwiczenia: z ostatnich czterech tygodni, żeby jedno zadanie nie przesądzało.
PRACTISE_DAYS = 28
PRACTISE_MIN_TASKS = 3
PRACTISE_BELOW = 60

MONTHS = (
    "stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października "
    "listopada grudnia"
).split()

INSTRUCTIONS = """Piszesz krótki opis tygodnia nauki matematyki dla rodzica nastolatka, który
przygotowuje się do egzaminu. Rodzic nie zna aplikacji i ma na to pół minuty.

Opis zaczyna się gotowym zdaniem o tym, ile było nauki. Ty dopisujesz resztę, bez powtarzania go.
Pole summary: jedno albo dwa krótkie zdania zwykłym, ciepłym językiem. Najpierw to, co poszło
dobrze, potem co jeszcze sprawia trudność i co czeka na zrobienie. Bez oceniania, pocieszania i
straszenia.
Pole tip: jedno krótkie zdanie: pytanie, które rodzic może zadać dziecku bez znajomości matematyki.
Pochwałę za regularność dodaj tylko wtedy, gdy nauka była prawie codziennie.

Zasady:
- Pisz tylko to, co wynika wprost z danych. Nie dopisuj poprawy, przyczyn, planów ani prognozy
  wyniku egzaminu. Gdy czegoś nie ma w danych, pomiń to.
- Nie podawaj żadnych liczb ani procentów, bo rodzic widzi je obok.
- Nie znasz imienia ani płci. Pisz „udało się przećwiczyć…”, „trudność sprawia…”, a w radzie
  „zapytaj, co…”. Nie używaj słów: zrobił, zrobiła, jego, jej, mu, sam, sama, syn, córka, nastolatek.
- Bez list, emotikonów i wykrzykników.

Przykład summary: „Dobrze idą ciągi, a najwięcej kłopotu sprawia na razie trygonometria. Jedna praca
domowa czeka jeszcze na zrobienie.”
Przykład tip: „Zapytaj, co w trygonometrii jest najmniej jasne.”"""

SCHEMA = {
    "type": "object",
    "properties": {"summary": {"type": "string"}, "tip": {"type": "string"}},
    "required": ["summary", "tip"],
    "additionalProperties": False,
}


class Settings(BaseModel):
    enabled: bool
    weekday: int = Field(ge=0, le=6)


class Address(BaseModel):
    email: str


class Key(BaseModel):
    key: str


def percent(part: int, whole: int) -> int:
    return round(100 * part / whole) if whole else 0


# Wszystko, co pokazuje podsumowanie siedmiu dni kończących się w last_day.
def collect(session: Session, account: Account, last_day: date) -> dict:
    first_day = last_day - timedelta(days=6)
    day = polish_day(Solution.created_at)
    rows = session.execute(
        select(day, CORRECTED_POINTS, Task.max_points, Topic.name)
        .join(Task, Task.id == Solution.task_id)
        .join(Topic, Topic.id == Task.topic_id)
        .outerjoin(SheetAttempt, SheetAttempt.id == Solution.sheet_attempt_id)
        .where(
            Solution.account_id == account.id,
            day.between(last_day - timedelta(days=PRACTISE_DAYS - 1), last_day),
        )
    ).all()

    days = [0] * 7
    previous_tasks = 0
    this_week, recent = {}, {}
    for solved_on, points, max_points, topic in rows:
        recent.setdefault(topic, []).append((points, max_points))
        if solved_on >= first_day:
            days[(solved_on - first_day).days] += 1
            this_week.setdefault(topic, []).append((points, max_points))
        elif solved_on >= first_day - timedelta(days=7):
            previous_tasks += 1

    def topics(groups):
        return [
            {
                "name": name,
                "tasks": len(solved),
                "percent": percent(sum(p for p, _ in solved), sum(m for _, m in solved)),
            }
            for name, solved in groups.items()
        ]

    practised = sorted(topics(this_week), key=lambda topic: (-topic["tasks"], topic["name"]))
    to_practise = sorted(
        (
            topic
            for topic in topics(recent)
            if topic["tasks"] >= PRACTISE_MIN_TASKS and topic["percent"] < PRACTISE_BELOW
        ),
        key=lambda topic: topic["percent"],
    )
    attempts = session.scalars(
        select(SheetAttempt)
        .where(
            SheetAttempt.account_id == account.id,
            polish_day(SheetAttempt.finished_at).between(first_day, last_day),
        )
        .order_by(SheetAttempt.finished_at)
    ).all()
    totals = sheets.final_points(session, attempts)
    homework = [
        # Bez liczby dobrych zadań w nieoddanym arkuszu: uczeń też jej jeszcze nie widzi.
        {
            key: work[key]
            for key in ("kind", "title", "sheet", "due_at", "done", "total", "finished", "result")
        }
        for work in homework_list(session, account)
        if work["available"]
        and (not work["finished"] or (work["due_at"] or "") >= first_day.isoformat())
    ]
    return {
        "first_day": first_day.isoformat(),
        "days": days,
        "tasks": sum(days),
        "previous_tasks": previous_tasks,
        "practised": practised[:4],
        "to_practise": to_practise[:3],
        "sheets": [
            sheets.finished_sheet(session, attempt, totals[attempt.id]) for attempt in attempts
        ],
        "homework": homework,
    }


def verdict(score: int) -> str:
    if score >= 75:
        return "idzie dobrze"
    return "idzie średnio" if score >= 50 else "sprawia trudność"


# Pierwsze zdanie opisu. Składa je program, bo model mylił się przy porównywaniu tygodni.
def opening(numbers: dict) -> str:
    tasks, previous = numbers["tasks"], numbers["previous_tasks"]
    active = sum(count > 0 for count in numbers["days"])
    if not tasks:
        return "W tym tygodniu nie było rozwiązanych zadań z matematyki."
    if active == 7:
        text = "W tym tygodniu nauka była codziennie"
    elif active >= 5:
        text = "W tym tygodniu nauka była prawie codziennie"
    elif active >= 3:
        text = "W tym tygodniu nauka była przez kilka dni"
    else:
        # Bez „niewiele”: w jeden dzień można zrobić kilkadziesiąt zadań.
        text = f"W tym tygodniu nauka była w {'dwóch dniach' if active == 2 else 'jednym dniu'}"
    if previous and tasks != previous:
        text += f", a zadań {'więcej' if tasks > previous else 'mniej'} niż tydzień wcześniej"
    return text + "."


# Oceny słowami zamiast procentów: z samych liczb model wyciągał wnioski, których w nich nie było.
def facts(numbers: dict) -> str:
    lines = [f"Gotowe pierwsze zdanie: {opening(numbers)}"]
    lines += [
        f"Temat ćwiczony w tym tygodniu: {topic['name']}, {verdict(topic['percent'])}"
        for topic in numbers["practised"]
    ]
    lines += [
        f"Temat z ostatnich tygodni, do którego warto wrócić: {topic['name']}"
        for topic in numbers["to_practise"]
    ]
    for sheet in numbers["sheets"]:
        score = verdict(percent(sheet["points"], sheet["max_points"]))
        lines.append(f"Rozwiązany cały arkusz egzaminacyjny: {score}")
    waiting = sum(not work["finished"] for work in numbers["homework"])
    if numbers["homework"]:
        lines.append(f"Prace domowe do zrobienia: {waiting or 'żadna, wszystkie są zrobione'}")
    return "\n".join(lines)


def plain_description(numbers: dict) -> dict:
    summary = opening(numbers)
    if numbers["to_practise"]:
        summary += f" Warto wrócić do tematu: {numbers['to_practise'][0]['name']}."
    tip = "Zapytaj, które zadanie było ostatnio najciekawsze."
    if not numbers["tasks"]:
        tip = "Zapytaj spokojnie, kiedy będzie dobry moment na powrót do zadań."
    return {"summary": summary, "tip": tip}


# Bez odpowiedzi modelu, albo gdy w opisie jest liczba, której nie ma w danych, zostają gotowe
# zdania: podsumowanie ma przyjść zawsze i zgadzać się z liczbami obok.
def describe(numbers: dict) -> tuple[dict, str | None, float | None]:
    text = facts(numbers)
    try:
        reply = ask(INSTRUCTIONS, [{"role": "user", "content": text}], schema=SCHEMA)
    except GradingUnavailable:
        return plain_description(numbers), None, None
    # Model czasem mimo zakazu powtarza gotowe zdanie.
    summary = reply.data["summary"].removeprefix(opening(numbers)).strip()
    tip = reply.data["tip"]
    if not set(re.findall(r"\d+", summary + tip)) <= set(re.findall(r"\d+", text)):
        return plain_description(numbers), None, reply.cost
    return {"summary": f"{opening(numbers)} {summary}", "tip": tip}, reply.model, reply.cost


def week_name(first_day: date) -> str:
    last_day = first_day + timedelta(days=6)
    start = f"{first_day.day}"
    if first_day.month != last_day.month:
        start += f" {MONTHS[first_day.month - 1]}"
    return f"{start}–{last_day.day} {MONTHS[last_day.month - 1]}"


def email_html(week: str, numbers: dict, description: dict, link: str) -> str:
    active = sum(count > 0 for count in numbers["days"])
    return f"""<!doctype html>
<html lang="pl"><body style="margin:0;padding:24px 12px;background:#e6e9f2;color:#101421;font:16px/1.5 Arial,sans-serif">
<div style="max-width:480px;margin:0 auto;padding:24px;border-radius:16px;background:#ffffff">
<p style="margin:0;color:#4a5270;font-size:14px">Matma po kolei · {week}</p>
<h1 style="margin:4px 0 16px;font-size:26px;line-height:1.2">Tydzień z matematyką</h1>
<p style="margin:0 0 16px">{escape(description["summary"])}</p>
<p style="margin:0 0 20px"><strong>Dni nauki: {active} z 7</strong><br><strong>Zadania: {numbers["tasks"]}</strong></p>
<a href="{link}" style="display:inline-block;padding:14px 22px;border-radius:12px;background:#101421;color:#ffffff;font-weight:bold;text-decoration:none">Zobacz cały tydzień</a>
</div>
<p style="max-width:480px;margin:16px auto 0;color:#4a5270;font-size:13px;text-align:center"><a href="{link}#wylacz" style="color:#4a5270">Nie chcę dostawać tych maili</a></p>
</body></html>"""


def mail_report(to: str, report: WeeklyReport, key: str):
    week = week_name(date.fromisoformat(report.numbers["first_day"]))
    link = f"{frontend_url()}/tydzien/{key}"
    subject = f"Tydzień z matematyką: {week}"
    text = (
        f"Tydzień z matematyką, {week}\n\n{report.description['summary']}\n\n"
        f"Cały tydzień: {link}\n\nNie chcę dostawać tych maili: {link}#wylacz\n"
    )
    mail.send_email(
        to,
        f"Próba: {subject}" if report.trial else subject,
        text,
        email_html(week, report.numbers, report.description, link),
        mail.WEEKLY_SENDER,
    )


def send_report(session: Session, account: Account, last_day: date):
    settings = session.get(WeeklyMail, account.id)
    # Zmiana dnia w środku tygodnia nie daje drugiego maila o tych samych dniach.
    sent_lately = session.scalar(
        select(WeeklyReport.id).where(
            WeeklyReport.account_id == account.id,
            WeeklyReport.trial.is_(False),
            WeeklyReport.last_day > last_day - timedelta(days=7),
        )
    )
    studied_lately = session.scalar(
        select(Solution.id)
        .where(
            Solution.account_id == account.id,
            polish_day(Solution.created_at) > last_day - timedelta(days=SILENT_AFTER),
        )
        .limit(1)
    )
    if sent_lately or not studied_lately:
        return
    numbers = collect(session, account, last_day)
    key = secrets.token_urlsafe(32)
    # Wiersz przed wysyłką: gdy serwer padnie w trakcie, mail najwyżej nie przyjdzie, ale nigdy
    # nie przyjdzie dwa razy.
    report_id = session.scalar(
        insert(WeeklyReport)
        .values(
            account_id=account.id,
            last_day=last_day,
            key_hash=token_hash(key),
            numbers=numbers,
            description=plain_description(numbers),
        )
        .on_conflict_do_nothing()
        .returning(WeeklyReport.id)
    )
    session.commit()
    if report_id is None:
        return
    report = session.get(WeeklyReport, report_id)
    report.description, report.model, report.cost = describe(numbers)
    session.commit()

    try:
        mail_report((settings and settings.email) or account.email, report, key)
    except OSError:
        # Następna próba za kilka minut. Błędy SMTP to też OSError.
        session.delete(report)
        session.commit()
        raise


# WEEKLY_MAIL mówi, komu wysyłać: „administratorzy” na próbę albo „wszyscy”.
def send_due(session: Session, now: datetime, audience: str):
    if now.hour < SEND_FROM_HOUR:
        return
    people = (
        select(Account)
        .join(Profile, Profile.account_id == Account.id)
        .outerjoin(WeeklyMail, WeeklyMail.account_id == Account.id)
        .where(
            func.cardinality(Profile.exams) > 0,
            func.coalesce(WeeklyMail.enabled, True),
            func.coalesce(WeeklyMail.weekday, 6) == now.weekday(),
        )
        .order_by(Account.id)
    )
    if audience != "wszyscy":
        people = people.where(Account.is_admin)
    for account in session.scalars(people).all():
        # Błąd przy jednym koncie nie może zatrzymać maili do pozostałych.
        try:
            send_report(session, account, now.date() - timedelta(days=1))
        except Exception:
            session.rollback()
            traceback.print_exc()


def send_in_background(stop: threading.Event, audience: str):
    while not stop.wait(CHECK_EVERY.total_seconds()):
        # Chwilowy brak bazy nie może zakończyć wątku, bo maile stanęłyby do następnego wdrożenia.
        try:
            with SessionLocal() as session:
                now = session.scalar(select(func.timezone("Europe/Warsaw", func.now())))
                send_due(session, now, audience)
        except Exception:
            traceback.print_exc()


@asynccontextmanager
async def lifespan(app: FastAPI):
    stop = threading.Event()
    if audience := os.environ.get("WEEKLY_MAIL"):
        threading.Thread(target=send_in_background, args=(stop, audience), daemon=True).start()
    yield
    stop.set()


def own_settings(session: Session, account: Account) -> WeeklyMail:
    settings = session.get(WeeklyMail, account.id)
    if settings is None:
        settings = WeeklyMail(account_id=account.id)
        session.add(settings)
        session.flush()
    return settings


def settings_view(account: Account, settings: WeeklyMail | None) -> dict:
    audience = os.environ.get("WEEKLY_MAIL")
    return {
        # Uczeń widzi, że wysyłka jeszcze nie ruszyła, zamiast czekać na maila.
        "running": audience == "wszyscy" or (audience is not None and account.is_admin),
        "enabled": settings.enabled if settings else True,
        "weekday": settings.weekday if settings else 6,
        "email": (settings and settings.email) or account.email,
        "account_email": account.email,
        "own_address": not (settings and settings.email),
        "new_email": settings.new_email if settings else None,
    }


@router.get("")
def read_settings(
    account: Account = Depends(current_account), session: Session = Depends(get_session)
):
    return settings_view(account, session.get(WeeklyMail, account.id))


@router.post("")
def save_settings(
    body: Settings,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    settings = own_settings(session, account)
    settings.enabled = body.enabled
    settings.weekday = body.weekday
    session.commit()
    return settings_view(account, settings)


# Adres konta działa od razu, bo jest już potwierdzony. Każdy inny czeka na kliknięcie w mailu.
@router.post("/email")
def change_email(
    body: Address,
    request: Request,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    email = normalized(body.email)
    settings = own_settings(session, account)
    if email == account.email:
        settings.email = None
        settings.new_email = settings.confirm_hash = settings.confirm_expires_at = None
        session.commit()
        return settings_view(account, settings)
    if problems := email_problems(email):
        raise HTTPException(status_code=422, detail=problems)
    key = secrets.token_urlsafe(32)
    send_limited_email(
        session,
        request,
        email,
        "Potwierdź adres do podsumowań nauki",
        f"Na koncie {account.email} w Matmie po kolei podano ten adres. Raz w tygodniu będzie tu "
        "przychodzić krótkie podsumowanie nauki matematyki.\n\n"
        f"Potwierdź, że chcesz je dostawać: {frontend_url()}/tydzien/potwierdz?klucz={key}\n\n"
        "Link działa przez 7 dni. Bez potwierdzenia nic więcej nie przyjdzie.",
    )
    settings.new_email = email
    settings.confirm_hash = token_hash(key)
    settings.confirm_expires_at = datetime.now(UTC) + CONFIRM_LENGTH
    session.commit()
    return settings_view(account, settings)


@router.post("/confirm")
def confirm_email(body: Key, session: Session = Depends(get_session)):
    settings = session.scalar(
        select(WeeklyMail).where(
            WeeklyMail.confirm_hash == token_hash(body.key),
            WeeklyMail.confirm_expires_at > datetime.now(UTC),
        )
    )
    if settings is None:
        raise HTTPException(status_code=404, detail=["Ten link już nie działa."])
    settings.email = settings.new_email
    settings.new_email = settings.confirm_hash = settings.confirm_expires_at = None
    session.commit()
    return {"email": settings.email}


def find_report(session: Session, key: str) -> WeeklyReport:
    report = session.scalar(select(WeeklyReport).where(WeeklyReport.key_hash == token_hash(key)))
    if report is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego podsumowania."])
    return report


# Bez logowania: wystarczy klucz z maila. Strona pokazuje tylko ten jeden tydzień.
@router.get("/reports/{key}")
def read_report(key: str, session: Session = Depends(get_session)):
    return find_report(session, key).view


@router.post("/reports/{key}/off", status_code=204)
def turn_off(key: str, session: Session = Depends(get_session)):
    report = find_report(session, key)
    # Administrator klikający w swojej próbie nie może wyłączyć maili uczniowi.
    if report.trial:
        return
    own_settings(session, session.get(Account, report.account_id)).enabled = False
    session.commit()


# Próba przed włączeniem maili uczniom: ostatnie siedem dni wybranego konta, zawsze na adres
# zalogowanego administratora.
@panel_router.post("/{account_id}/trial")
def send_trial(
    account_id: int,
    admin: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    if not admin.is_admin:
        raise HTTPException(status_code=403, detail=["To konto nie ma roli administratora."])
    student = session.get(Account, account_id)
    if student is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego konta."])
    last_day = session.scalar(select(polish_day(func.now()))) - timedelta(days=1)
    numbers = collect(session, student, last_day)
    description, model, cost = describe(numbers)
    key = secrets.token_urlsafe(32)
    report = WeeklyReport(
        account_id=student.id,
        last_day=last_day,
        trial=True,
        key_hash=token_hash(key),
        numbers=numbers,
        description=description,
        model=model,
        cost=cost,
    )
    try:
        mail_report(admin.email, report, key)
    except OSError:
        raise HTTPException(
            status_code=502, detail=["Nie udało się wysłać maila. Spróbuj za chwilę."]
        )
    session.add(report)
    session.commit()
    return {"email": admin.email}
