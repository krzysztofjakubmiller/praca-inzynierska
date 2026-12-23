from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.access import require_admin
from app.db import get_session
from app.models import (
    Account,
    AiRequest,
    Homework,
    LoginSession,
    Profile,
    ReviewCard,
    SheetAttempt,
    Solution,
    Task,
    TheoryAnswer,
)

router = APIRouter(prefix="/api/panel/accounts", dependencies=[Depends(require_admin)])

RECENT = timedelta(days=30)


def by_account(session: Session, model, *columns) -> dict[int, dict]:
    rows = session.execute(
        select(model.account_id, *columns).group_by(model.account_id)
    ).mappings()
    return {row["account_id"]: dict(row) for row in rows}


# Jedno zapytanie na tabelę, a nie na konto, żeby lista nie zwalniała z liczbą kont.
@router.get("")
def accounts(session: Session = Depends(get_session)):
    recent = datetime.now(UTC) - RECENT
    ai = by_account(
        session,
        AiRequest,
        func.coalesce(func.sum(AiRequest.cost), 0).label("cost"),
        func.coalesce(func.sum(AiRequest.cost).filter(AiRequest.created_at >= recent), 0).label(
            "recent_cost"
        ),
        func.count().filter(AiRequest.kind == "pytanie").label("questions"),
        func.count().filter(AiRequest.kind == "rozwiazanie").label("shown_solutions"),
        func.count().filter(AiRequest.kind.in_(["ocena", "dopytanie"])).label("grades"),
        func.count().filter(AiRequest.kind == "ocena-trudnosci").label("ratings"),
        func.count()
        .filter(AiRequest.feedback.in_(["pomoglo", "zgadzam-sie"]))
        .label("good_feedback"),
        func.count()
        .filter(AiRequest.feedback.in_(["nie-pomoglo", "nie-zgadzam-sie"]))
        .label("bad_feedback"),
        func.max(AiRequest.created_at).label("last"),
    )
    solved = {
        row["account_id"]: dict(row)
        for row in session.execute(
            select(
                Solution.account_id,
                func.count().label("solutions"),
                func.count().filter(Solution.created_at >= recent).label("recent_solutions"),
                func.count(Solution.task_id.distinct()).label("tasks"),
                func.sum(Solution.points).label("points"),
                func.sum(Task.max_points).label("max_points"),
                func.max(Solution.created_at).label("last"),
            )
            .join(Task, Task.id == Solution.task_id)
            .group_by(Solution.account_id)
        ).mappings()
    }
    sheets = by_account(
        session,
        SheetAttempt,
        func.count().label("started"),
        func.count(SheetAttempt.finished_at).label("finished"),
        func.max(SheetAttempt.started_at).label("last"),
    )
    theory = by_account(
        session,
        TheoryAnswer,
        func.count().label("answers"),
        func.count().filter(TheoryAnswer.correct).label("correct"),
        func.max(TheoryAnswer.created_at).label("last"),
    )
    reviews = by_account(session, ReviewCard, func.count().label("cards"))
    homework = by_account(session, Homework, func.count().label("given"))
    logins = by_account(session, LoginSession, func.max(LoginSession.created_at).label("last"))
    profiles = {row.account_id: row for row in session.scalars(select(Profile))}
    people = session.scalars(select(Account).order_by(Account.id)).all()
    labels = {account.id: account.label for account in people}

    def summary(account: Account) -> dict:
        profile = profiles.get(account.id)
        activity = [
            rows[account.id]["last"]
            for rows in (ai, solved, sheets, theory, logins)
            if account.id in rows
        ]
        requests = ai.get(account.id, {})
        solutions = solved.get(account.id, {})
        attempts = sheets.get(account.id, {})
        exercises = theory.get(account.id, {})
        return {
            "id": account.id,
            "label": account.label,
            "created_at": account.created_at,
            "last_active": max(activity, default=None),
            "google": account.google_id is not None,
            "is_admin": account.is_admin,
            "is_tutor": account.is_tutor,
            "tutor": labels.get(account.tutor_id),
            "exams": profile.exams if profile else [],
            "exam_year": profile.exam_year if profile else None,
            "target_percent": profile.target_percent if profile else None,
            "ai_cost": requests.get("cost", 0),
            "ai_recent_cost": requests.get("recent_cost", 0),
            "ai_questions": requests.get("questions", 0),
            "ai_shown_solutions": requests.get("shown_solutions", 0),
            "ai_grades": requests.get("grades", 0),
            "ai_ratings": requests.get("ratings", 0),
            "ai_good_feedback": requests.get("good_feedback", 0),
            "ai_bad_feedback": requests.get("bad_feedback", 0),
            "solutions": solutions.get("solutions", 0),
            "recent_solutions": solutions.get("recent_solutions", 0),
            "tasks": solutions.get("tasks", 0),
            "points": solutions.get("points", 0),
            "max_points": solutions.get("max_points", 0),
            "sheets_started": attempts.get("started", 0),
            "sheets_finished": attempts.get("finished", 0),
            "exercises": exercises.get("answers", 0),
            "exercises_correct": exercises.get("correct", 0),
            "review_cards": reviews.get(account.id, {}).get("cards", 0),
            "homework": homework.get(account.id, {}).get("given", 0),
        }

    return [summary(account) for account in people]
