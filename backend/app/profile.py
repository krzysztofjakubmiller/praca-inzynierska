import zlib
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import Date, Select, String, and_, cast, exists, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.access import require_admin
from app.accounts import current_account
from app.book_e8 import NUMBERS, done_stations
from app.db import get_session
from app.models import (
    Account,
    Exam,
    Homework,
    Profile,
    ReviewCard,
    SheetAttempt,
    Solution,
    Task,
    Topic,
)

router = APIRouter(prefix="/api/profile")
panel_router = APIRouter(
    prefix="/api/panel/students", dependencies=[Depends(require_admin)]
)

# Dni egzaminu z matematyki z harmonogramu CKE, dopisywane co roku po komunikacie dyrektora CKE.
EXAM_DATES = {
    (2027, "matura-podstawowa"): date(2027, 5, 5),
    (2027, "matura-rozszerzona"): date(2027, 5, 11),
    (2027, "e8"): date(2027, 5, 11),
}

# Zadanie gotowe dla ucznia: sprawdzone w panelu, a otwarte także z zasadami oceniania, bez
# których nie da się go ocenić. Ten sam warunek we wszystkich zapytaniach ucznia i w postępie.
READY_FOR_STUDENT = and_(
    Task.review_status == "sprawdzone",
    or_(Task.answer_format != "otwarte", Task.scoring.is_not(None)),
)

# Punkty z poprawką wpisaną na wyniku arkusza, w tym samym pierwszeństwie co task_points
# w sheets.py: admin, potem uczeń, potem program albo Konduktor.
def corrected_points(solution, attempt):
    manual = attempt.manual_points[cast(solution.task_id, String)]
    return func.coalesce(
        manual["admin"].as_integer(), manual["uczen"].as_integer(), solution.points
    )


CORRECTED_POINTS = corrected_points(Solution, SheetAttempt)

EXAMS = ("matura-podstawowa", "matura-rozszerzona", "e8")

# Ile powtórek może przyjść jednego dnia przy „mało”, „średnio” i „dużo”. Jedyne miejsce z tymi
# liczbami: kolejka powtórek liczy z nich limit, a frontend dostaje liczbę razem z profilem.
DAILY_REVIEW_LIMITS = {"malo": 10, "srednio": 20, "duzo": 40}

# Ile nowych zadań z tematów zaznaczonych przez korepetytora dochodzi dziennie poza tym limitem.
DAILY_NEW_TASKS = 3

LEARNING_DIFFICULTIES = ("brak", "specyficzne", "dyskalkulia")


class ProfileData(BaseModel):
    exams: list[str]
    exam_year: int
    target_percent: int | None
    theme: str
    dark_shade: str
    daily_reviews: str
    learning_difficulties: str
    # Domyślna wartość jest dla kart otwartych przed wdrożeniem, które tego pola nie wysyłają.
    just_pass: bool = False


def default_exam_year(today: date) -> int:
    # Matury kończą się w maju, więc od czerwca uczeń przygotowuje się już do następnej.
    return today.year if today.month <= 5 else today.year + 1


def exam_years(today: date) -> list[int]:
    first = default_exam_year(today)
    return [first, first + 1, first + 2]


# Bez terminu w słowniku odliczanie celuje w początek maja, kiedy zaczynają się egzaminy.
def exam_date(year: int, exam: str) -> date:
    return EXAM_DATES.get((year, exam), date(year, 5, 3))


def problems(data: ProfileData) -> list[str]:
    found = []
    if not set(data.exams) <= set(EXAMS) or len(set(data.exams)) < len(data.exams):
        found.append("Wybierz egzamin: maturę podstawową, rozszerzoną albo egzamin ósmoklasisty.")
    elif "e8" in data.exams and len(data.exams) > 1:
        found.append("Egzaminu ósmoklasisty nie da się połączyć z maturą.")
    years = exam_years(date.today())
    if data.exam_year not in years:
        found.append(f"Wybierz rok egzaminu: {years[0]}, {years[1]} albo {years[2]}.")
    if data.target_percent is not None and not 1 <= data.target_percent <= 100:
        found.append("Cel podaj w procentach, od 1 do 100.")
    if data.theme not in ("light", "dark"):
        found.append("Wybierz motyw: jasny albo ciemny.")
    if data.dark_shade not in ("grey", "black", "navy"):
        found.append("Wybierz odcień ciemnego motywu: szary, czarny albo granatowy.")
    if data.daily_reviews not in DAILY_REVIEW_LIMITS:
        found.append("Wybierz liczbę powtórek na dzień: mało, średnio albo dużo.")
    if data.learning_difficulties not in LEARNING_DIFFICULTIES:
        found.append("Wybierz opinię o trudnościach w uczeniu się z listy.")
    return found


def response(session: Session, data: ProfileData, account: Account) -> dict:
    # Administrator nie wybiera biletu: ma od razu wszystkie egzaminy, także E8 obok matur.
    exams = list(EXAMS) if account.is_admin else data.exams
    # Prace poprzedniego korepetytora znikają z listy, więc nie zapalają też kropki.
    new_homework = exists().where(
        Homework.account_id == account.id,
        Homework.tutor_id == account.tutor_id,
        Homework.seen_at.is_(None),
    )
    return data.model_dump() | {
        "exams": exams,
        "is_admin": account.is_admin,
        "is_tutor": account.is_tutor,
        "has_tutor": account.tutor_id is not None,
        "new_homework": session.scalar(select(new_homework)),
        "exam_years": exam_years(date.today()),
        "exam_dates": {exam: exam_date(data.exam_year, exam).isoformat() for exam in EXAMS},
        "daily_review_limit": DAILY_REVIEW_LIMITS[data.daily_reviews],
    }


def default_profile() -> ProfileData:
    return ProfileData(
        exams=[],
        exam_year=default_exam_year(date.today()),
        target_percent=None,
        theme="light",
        dark_shade="navy",
        daily_reviews="srednio",
        learning_difficulties="brak",
    )


@router.get("")
def read_profile(
    account: Account = Depends(current_account), session: Session = Depends(get_session)
):
    profile = session.get(Profile, account.id)
    if profile is None:
        data = default_profile()
    else:
        data = ProfileData.model_validate(profile, from_attributes=True)
    return response(session, data, account)


@router.put("")
def save_profile(
    data: ProfileData,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    # Egzaminy administratora nie leżą w bazie, bo E8 z maturą łamałby jej ograniczenie.
    if account.is_admin:
        data = data.model_copy(update={"exams": []})
    found = problems(data)
    if found:
        raise HTTPException(status_code=422, detail=found)
    session.merge(Profile(account_id=account.id, **data.model_dump()))
    session.commit()
    return response(session, data, account)


# Ile dni wstecz pokazuje kalendarz nauki i ile dni naprzód wykres powtórek.
HISTORY_DAYS = 140
REVIEW_DAYS = 14
# Tyle ostatnich rozwiązań liczy się do skuteczności, tak jak na mapie.
RECENT_SOLUTIONS = 20


# Dzień w Polsce, bo uczeń liczy dni nauki od swojej północy, a nie od północy UTC.
def polish_day(moment):
    return cast(func.timezone("Europe/Warsaw", moment), Date)


# Tematy zaznaczone przez korepetytora są dla ucznia zrobione w całości. Nic się przy tym nie
# zapisuje w rozwiązaniach, więc po odznaczeniu wraca to, co uczeń naprawdę zrobił sam.
def studied_topics(session: Session, account_id: int, exam: str) -> list[str]:
    profile = session.get(Profile, account_id)
    marked = profile.studied_topics.get(exam, []) if profile else []
    return done_stations(marked) if exam == "e8" else marked


# Zadania z tych tematów, których uczeń jeszcze nie ocenił, więc nie mają karty powtórek.
def studied_without_card(session: Session, account_id: int, exam: str) -> Select:
    cards = select(ReviewCard.task_id).where(ReviewCard.account_id == account_id)
    return (
        select(Task.id)
        .join(Topic, Topic.id == Task.topic_id)
        .join(Exam, Exam.id == Task.exam_id)
        .where(
            Exam.code == exam,
            Topic.code.in_(studied_topics(session, account_id, exam)),
            Task.id.not_in(cards),
            READY_FOR_STUDENT,
        )
    )


# Zadania z tych tematów, które uczeń pierwszy raz dostał w dzisiejszych powtórkach, z tematem.
def first_done_today(session: Session, account_id: int, exam: str) -> dict[int, str]:
    today = polish_day(func.now())
    rated_before = select(Solution.task_id).where(
        Solution.account_id == account_id,
        Solution.rating.is_not(None),
        polish_day(Solution.created_at) < today,
    )
    rows = session.execute(
        select(Task.id, Topic.code)
        .join(Topic, Topic.id == Task.topic_id)
        .join(Exam, Exam.id == Task.exam_id)
        .join(Solution, Solution.task_id == Task.id)
        .where(
            Exam.code == exam,
            Topic.code.in_(studied_topics(session, account_id, exam)),
            Solution.account_id == account_id,
            Solution.mode == "powtorka",
            polish_day(Solution.created_at) == today,
            Task.id.not_in(rated_before),
        )
    )
    return {task_id: code for task_id, code in rows}


# Nowe zadania z tych tematów w stałej losowej kolejności. Zależy ona tylko od konta i zadania,
# więc odświeżenie strony nie zmienia wylosowanych zadań, a pominięte czeka do następnego dnia.
def new_tasks(session: Session, account_id: int, exam: str) -> list[tuple[int, str]]:
    rows = session.execute(
        studied_without_card(session, account_id, exam).add_columns(Topic.code)
    ).all()
    return sorted(
        ((task_id, code) for task_id, code in rows),
        key=lambda row: zlib.crc32(f"{account_id}-{row[0]}".encode()),
    )


# Zadania na jeden dzień: najwyżej jedno z tematu i razem z już zrobionymi najwyżej
# DAILY_NEW_TASKS. finished to tematy, z których dzisiejsze zadanie jest już ocenione.
def tasks_for_day(waiting: list[tuple[int, str]], finished: set[str]) -> dict[str, int]:
    chosen: dict[str, int] = {}
    for task_id, code in waiting:
        if len(chosen) + len(finished) >= DAILY_NEW_TASKS:
            break
        if code not in finished:
            chosen.setdefault(code, task_id)
    return chosen


# Dzisiejsze nowe zadania z tych tematów. Po pierwszej ocenie prowadzi je już FSRS.
def first_reviews(session: Session, account_id: int, exam: str) -> dict[str, int]:
    waiting = new_tasks(session, account_id, exam)
    unseen = {task_id for task_id, _ in waiting}
    done = first_done_today(session, account_id, exam)
    return tasks_for_day(waiting, {code for task_id, code in done.items() if task_id not in unseen})


# Fakty do odznak, których frontend nie policzy z postępu na mapie ani z powtórek: czy jest
# dobrze rozwiązane zadanie, czy któreś udało się po wcześniejszym błędzie, czy uczeń oddał cały
# arkusz i czy ma jakieś powtórki (bez nich brak zaległości nic nie znaczy).
def badge_facts(session: Session, account_id: int, exam: str) -> dict[str, bool]:
    exam_id = select(Exam.id).where(Exam.code == exam).scalar_subquery()
    solved = (
        select(Solution.id)
        .join(Task, Task.id == Solution.task_id)
        .outerjoin(SheetAttempt, SheetAttempt.id == Solution.sheet_attempt_id)
        .where(
            Solution.account_id == account_id,
            Task.exam_id == exam_id,
            CORRECTED_POINTS == Task.max_points,
        )
    )
    earlier = aliased(Solution)
    earlier_attempt = aliased(SheetAttempt)
    recovered = solved.join(
        earlier,
        and_(
            earlier.account_id == account_id,
            earlier.task_id == Solution.task_id,
            earlier.id < Solution.id,
        ),
    ).outerjoin(
        earlier_attempt, earlier_attempt.id == earlier.sheet_attempt_id
    ).where(corrected_points(earlier, earlier_attempt) < Task.max_points)
    sheet = select(SheetAttempt.id).where(
        SheetAttempt.account_id == account_id,
        SheetAttempt.exam_id == exam_id,
        SheetAttempt.finished_at.is_not(None),
    )
    reviews = (
        select(ReviewCard.task_id)
        .join(Task, Task.id == ReviewCard.task_id)
        .where(ReviewCard.account_id == account_id, Task.exam_id == exam_id)
    )
    facts = {"solved": solved, "recovered": recovered, "sheet": sheet, "reviews": reviews}
    return {name: session.scalar(select(query.exists())) for name, query in facts.items()}


# Dane do wykresów postępu, które nie wynikają z samej mapy: dni nauki, skuteczność ostatnich
# zadań i powtórki na najbliższe dni. Linie i stany tematów frontend liczy z postępu na mapie.
@router.get("/stats/{exam}")
def read_stats(
    exam: str,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    today = session.scalar(select(polish_day(func.now())))
    first = today - timedelta(days=HISTORY_DAYS - 1)
    day = polish_day(Solution.created_at)
    per_day = dict(
        session.execute(
            select(day, func.count())
            .join(Task, Task.id == Solution.task_id)
            .join(Exam, Exam.id == Task.exam_id)
            .where(Solution.account_id == account.id, Exam.code == exam, day >= first)
            .group_by(day)
        ).all()
    )
    days = [per_day.get(first + timedelta(days=offset), 0) for offset in range(HISTORY_DAYS)]

    recent = session.execute(
        select(CORRECTED_POINTS, Task.max_points)
        .join(Task, Task.id == Solution.task_id)
        .join(Exam, Exam.id == Task.exam_id)
        .outerjoin(SheetAttempt, SheetAttempt.id == Solution.sheet_attempt_id)
        .where(Solution.account_id == account.id, Exam.code == exam)
        .order_by(Solution.created_at.desc())
        .limit(RECENT_SOLUTIONS)
    ).all()

    # Zaległe powtórki wliczają się do dzisiejszych, a osobno podaje się, ile ich jest.
    due_day = func.greatest(polish_day(ReviewCard.due), today)
    due = dict(
        session.execute(
            select(due_day, func.count())
            .join(Task, Task.id == ReviewCard.task_id)
            .join(Exam, Exam.id == Task.exam_id)
            .where(
                ReviewCard.account_id == account.id,
                Exam.code == exam,
                Task.review_status == "sprawdzone",
                polish_day(ReviewCard.due) < today + timedelta(days=REVIEW_DAYS),
            )
            .group_by(due_day)
        ).all()
    )
    # Dochodzą nowe zadania z tematów od korepetytora, rozłożone na kolejne dni.
    waiting = new_tasks(session, account.id, exam)
    coming = first_reviews(session, account.id, exam)
    for offset in range(REVIEW_DAYS):
        review_day = today + timedelta(days=offset)
        due[review_day] = due.get(review_day, 0) + len(coming)
        waiting = [row for row in waiting if row[0] not in coming.values()]
        coming = tasks_for_day(waiting, set())
    overdue = session.scalar(
        select(func.count())
        .select_from(ReviewCard)
        .join(Task, Task.id == ReviewCard.task_id)
        .join(Exam, Exam.id == Task.exam_id)
        .where(
            ReviewCard.account_id == account.id,
            Exam.code == exam,
            Task.review_status == "sprawdzone",
            polish_day(ReviewCard.due) < today,
        )
    )
    return {
        "today": today.isoformat(),
        "days": days,
        "recent_score": (
            sum(points == max_points for points, max_points in recent) / len(recent)
            if recent
            else None
        ),
        "reviews_ahead": [
            due.get(today + timedelta(days=offset), 0) for offset in range(REVIEW_DAYS)
        ],
        "overdue": overdue,
        "badges": badge_facts(session, account.id, exam),
    }


# Na maturach korepetytor zaznacza przerobione tematy z mapy, a na egzaminie ósmoklasisty numery
# tematów z książki, z której uczy.
STUDIED_EXAMS = ("matura-podstawowa", "matura-rozszerzona")


class StudiedTopics(BaseModel):
    topics: dict[str, list[str]]


@panel_router.get("")
def students(session: Session = Depends(get_session)):
    rows = session.execute(
        select(Account, Profile.studied_topics)
        .outerjoin(Profile, Profile.account_id == Account.id)
        .order_by(Account.email)
    ).all()
    return [
        {"id": account.id, "label": account.label, "studied_topics": topics or {}}
        for account, topics in rows
    ]


@panel_router.put("/{account_id}/topics")
def save_studied_topics(
    account_id: int, body: StudiedTopics, session: Session = Depends(get_session)
):
    if session.get(Account, account_id) is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego ucznia."])
    known = set(
        session.execute(
            select(Exam.code, Topic.code)
            .join(Topic, Topic.exam_id == Exam.id)
            .where(Exam.code.in_(STUDIED_EXAMS))
        ).all()
    ) | {("e8", number) for number in NUMBERS}
    if any((exam, code) not in known for exam, codes in body.topics.items() for code in codes):
        raise HTTPException(status_code=422, detail=["Nie ma takiego tematu."])
    profile = session.get(Profile, account_id)
    if profile is None:
        profile = Profile(account_id=account_id, **default_profile().model_dump())
        session.add(profile)
    profile.studied_topics = {
        exam: sorted(set(codes)) for exam, codes in body.topics.items() if codes
    }
    session.commit()
    return {"studied_topics": profile.studied_topics}
