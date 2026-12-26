from datetime import UTC, date, datetime, time, timedelta

from fsrs import Card, Rating, Scheduler, State
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Profile, ReviewCard, SheetAttempt, Solution, Task
from app.profile import DAILY_REVIEW_LIMITS, default_exam_year, exam_date

# Bez kroków w minutach: zadanie z błędem wraca najwcześniej następnego dnia, bo to samo zadanie
# po 10 minutach sprawdzałoby pamięć odpowiedzi, a nie umiejętność.
SCHEDULER = Scheduler(learning_steps=(), relearning_steps=())

RATINGS = {
    "latwy": Rating.Easy,
    "sredni": Rating.Good,
    "trudny": Rating.Hard,
    "bardzo-trudny": Rating.Again,
}

STATES = {State.Learning: "nauka", State.Review: "powtorka", State.Relearning: "ponowna-nauka"}

LEVELS = {"matura-podstawowa": "podstawowa", "matura-rozszerzona": "rozszerzona", "e8": "e8"}


# Doba liczy się od północy w Polsce. Strefę czasową zna baza, więc Python nie potrzebuje
# do tego dodatkowej paczki z danymi stref.
def day_start():
    local_now = func.timezone("Europe/Warsaw", func.now())
    return func.timezone("Europe/Warsaw", func.date_trunc("day", local_now))


def update_card(
    session: Session, account_id: int, task_id: int, rating: str, now: datetime
) -> ReviewCard:
    row = session.get(ReviewCard, (account_id, task_id))
    if row is None:
        card = Card()
        row = ReviewCard(account_id=account_id, task_id=task_id)
        session.add(row)
    else:
        state = next(key for key, value in STATES.items() if value == row.state)
        card = Card(
            state=state,
            step=row.step,
            stability=row.stability,
            difficulty=row.difficulty,
            due=row.due,
            last_review=row.last_review,
        )
    card, _ = SCHEDULER.review_card(card, RATINGS[rating], now)
    row.state = STATES[card.state]
    row.step = card.step
    row.stability = card.stability
    row.difficulty = card.difficulty
    row.due = card.due
    row.last_review = card.last_review
    return row


# Pierwszeństwo ocen zadania: admin, potem uczeń, potem program albo konduktor.
def task_points(points: int, manual: dict[str, int]) -> int:
    return manual.get("admin", manual.get("uczen", points))


CARD_FIELDS = ("state", "step", "stability", "difficulty")


# Zadanie z oddanego arkusza bez pełnych punktów wraca w powtórkach jako trudne, bez klikania.
# Wołane po oddaniu i po każdej zmianie punktów: dokłada kartę albo cofa ją, gdy punkty są już
# pełne. Ocena ucznia ma pierwszeństwo, więc po niej karty już nie rusza.
def sync_sheet_card(
    session: Session, attempt: SheetAttempt, task: Task, solution: Solution | None
):
    if attempt.review_cards is None or (solution and solution.rating):
        return
    manual = attempt.manual_points.get(str(task.id), {})
    points = task_points(solution.points if solution else 0, manual)
    # Dowód bez oceny ma w rozwiązaniu zero, które nic nie mówi o uczniu.
    ungraded = solution and (solution.open_answer or {}).get("checked") == "bez-oceny"
    if points == task.max_points or (ungraded and not manual):
        undo_sheet_card(session, attempt, task.id)
    elif str(task.id) not in attempt.review_cards:
        row = session.get(ReviewCard, (attempt.account_id, task.id))
        # Zadanie powtórzone już po oddaniu arkusza ma kartę z nowszego rozwiązania.
        if row and attempt.finished_at and row.last_review > attempt.finished_at:
            return
        before = row and {
            **{field: getattr(row, field) for field in CARD_FIELDS},
            "due": row.due.isoformat(),
            "last_review": row.last_review and row.last_review.isoformat(),
        }
        now = datetime.now(UTC)
        update_card(session, attempt.account_id, task.id, "trudny", now)
        attempt.review_cards = attempt.review_cards | {
            str(task.id): {"at": now.isoformat(), "before": before}
        }


# Przywraca kartę sprzed oddania arkusza. False, gdy uczeń zdążył już powtórzyć to zadanie: karta
# liczy się wtedy od nowszego rozwiązania i arkusz jej nie zmienia.
def undo_sheet_card(session: Session, attempt: SheetAttempt, task_id: int) -> bool:
    saved = (attempt.review_cards or {}).get(str(task_id))
    if saved is None:
        return True
    row = session.get(ReviewCard, (attempt.account_id, task_id))
    if row.last_review != datetime.fromisoformat(saved["at"]):
        return False
    attempt.review_cards = {
        key: value for key, value in attempt.review_cards.items() if key != str(task_id)
    }
    before = saved["before"]
    if before is None:
        session.delete(row)
        session.flush()
        return True
    for field in CARD_FIELDS:
        setattr(row, field, before[field])
    row.due = datetime.fromisoformat(before["due"])
    row.last_review = before["last_review"] and datetime.fromisoformat(before["last_review"])
    return True


# Początek dnia matury ucznia. Termin powtórki od tej chwili znaczy, że w dniu matury uczeń
# jeszcze będzie pamiętał zadanie lepiej niż na 90%, więc przed maturą nie musi do niego wracać.
def exam_start(session: Session, account_id: int, exam: str) -> datetime:
    profile = session.get(Profile, account_id)
    year = profile.exam_year if profile else default_exam_year(date.today())
    return datetime.combine(exam_date(year, LEVELS.get(exam, "podstawowa")), time(), UTC)


def daily_limit(session: Session, account_id: int) -> int:
    profile = session.get(Profile, account_id)
    return DAILY_REVIEW_LIMITS[profile.daily_reviews if profile else "srednio"]


def tomorrow():
    return day_start() + timedelta(days=1)
