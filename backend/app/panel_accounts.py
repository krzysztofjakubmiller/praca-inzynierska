import json
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.access import require_admin
from app.db import get_session
from app.models import (
    Account,
    AiRequest,
    Brief,
    Homework,
    LoginSession,
    Profile,
    ReviewCard,
    SheetAttempt,
    Solution,
    SourceKind,
    Task,
    TheoryAnswer,
    WeeklyReport,
)
from app.profile import CORRECTED_POINTS, polish_day
from app.progress import HISTORY_LIMIT, solved_tasks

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
                func.sum(CORRECTED_POINTS).label("points"),
                func.sum(Task.max_points).label("max_points"),
                func.max(Solution.created_at).label("last"),
            )
            .join(Task, Task.id == Solution.task_id)
            .outerjoin(SheetAttempt, SheetAttempt.id == Solution.sheet_attempt_id)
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
    # Briefy zamawia korepetytor, więc ich koszt nie wchodzi do kosztu ucznia.
    briefs = by_account(
        session,
        Brief,
        func.count().label("count"),
        func.coalesce(func.sum(Brief.cost), 0).label("cost"),
    )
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
            "briefs": briefs.get(account.id, {}).get("count", 0),
            "brief_cost": briefs.get(account.id, {}).get("cost", 0),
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


# Zużycie AI według rodzaju zapytania i dzień po dniu, razem z rozwiązanymi zadaniami, żeby było
# widać, czy pomoc AI idzie w parze z pracą. Bez konta: wszyscy razem.
def usage(session: Session, account_id: int | None = None) -> dict:
    def mine(query, model):
        return query if account_id is None else query.where(model.account_id == account_id)

    totals = (
        func.count().label("requests"),
        func.coalesce(func.sum(AiRequest.cost), 0).label("cost"),
    )
    kinds = session.execute(
        mine(
            select(
                AiRequest.kind,
                *totals,
                func.sum(AiRequest.input_tokens).label("input_tokens"),
                func.sum(AiRequest.output_tokens).label("output_tokens"),
                func.avg(AiRequest.seconds).label("seconds"),
            ),
            AiRequest,
        )
        .group_by(AiRequest.kind)
        .order_by(func.sum(AiRequest.cost).desc())
    ).mappings()
    asked_on = polish_day(AiRequest.created_at).label("day")
    solved_on = polish_day(Solution.created_at).label("day")
    asked = session.execute(
        mine(select(asked_on, *totals), AiRequest).group_by(asked_on)
    ).mappings()
    solved = session.execute(
        mine(
            select(
                solved_on,
                func.count().label("solutions"),
                func.sum(CORRECTED_POINTS).label("points"),
                func.sum(Task.max_points).label("max_points"),
            )
            .join(Task, Task.id == Solution.task_id)
            .outerjoin(SheetAttempt, SheetAttempt.id == Solution.sheet_attempt_id),
            Solution,
        ).group_by(solved_on)
    ).mappings()
    empty = {"requests": 0, "cost": 0, "solutions": 0, "points": 0, "max_points": 0}
    days = {}
    for row in [*asked, *solved]:
        days.setdefault(row["day"], dict(empty)).update(row)
    return {
        "kinds": [dict(row) for row in kinds],
        "days": [days[day] for day in sorted(days, reverse=True)],
    }


# Oceny są w bazie jako JSON; do czytania wystarcza to, co zobaczył uczeń.
def reply_text(request: AiRequest) -> str:
    if request.kind in ("pytanie", "rozwiazanie"):
        return request.reply
    reply = json.loads(request.reply)
    if request.kind == "ocena-trudnosci":
        return reply["reason"]
    if reply.get("question"):
        return reply["question"]
    return f"Punkty: {reply['points']}. {reply['explanation']}"


def ai_requests(session: Session, account_id: int) -> list[dict]:
    rows = session.execute(
        select(AiRequest, Task, SourceKind.name)
        .outerjoin(Task, Task.id == AiRequest.task_id)
        .outerjoin(SourceKind, SourceKind.id == Task.source_kind_id)
        .where(AiRequest.account_id == account_id)
        .order_by(AiRequest.id.desc())
        .limit(HISTORY_LIMIT)
    )
    return [
        {
            "id": request.id,
            "created_at": request.created_at,
            "kind": request.kind,
            "exercise_key": request.exercise_key,
            "task": task
            and {
                "id": task.id,
                "source": source,
                "year": task.year,
                "month": task.month,
                "formula": task.formula,
                "number": task.number,
                "subnumber": task.subnumber,
            },
            "photo": request.image is not None or request.image_file is not None,
            "text": request.text,
            "reply": reply_text(request),
            "model": request.model,
            "input_tokens": request.input_tokens,
            "output_tokens": request.output_tokens,
            "cost": request.cost,
            "seconds": request.seconds,
            "feedback": request.feedback,
            "feedback_comment": request.feedback_comment,
        }
        for request, task, source in rows
    ]


@router.get("/usage")
def everyone_usage(session: Session = Depends(get_session)):
    return usage(session)


@router.get("/{account_id}")
def account_data(account_id: int, session: Session = Depends(get_session)):
    summary = next((row for row in accounts(session) if row["id"] == account_id), None)
    if summary is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego konta."])
    solutions = session.scalars(
        select(Solution)
        .where(Solution.account_id == account_id)
        .order_by(Solution.id.desc())
        .limit(HISTORY_LIMIT)
    ).all()
    weeks = session.scalars(
        select(WeeklyReport)
        .where(WeeklyReport.account_id == account_id, WeeklyReport.trial.is_(False))
        .order_by(WeeklyReport.last_day.desc())
    )
    return {
        "summary": summary,
        **usage(session, account_id),
        "requests": ai_requests(session, account_id),
        "solutions": solved_tasks(session, solutions),
        "weeks": [week.view for week in weeks],
    }
