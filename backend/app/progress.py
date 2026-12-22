from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.access import require_admin
from app.db import get_session
from app.models import Account, Exam, SheetAttempt, Solution, SourceKind, Task, Topic
from app.practice import sent_as
from app.sheets import sheet_info

router = APIRouter(
    prefix="/api/panel/progress", dependencies=[Depends(require_admin)]
)

# Historia ucznia rośnie przez cały rok, a właściciela interesują ostatnie tygodnie.
HISTORY_LIMIT = 500


# Arkusze zaczęte i nieoddane. Serwer zna z nich tylko zadania, które uczeń już sprawdził;
# reszta odpowiedzi do oddania arkusza jest w przeglądarce ucznia.
@router.get("/sheets")
def started_sheets(session: Session = Depends(get_session)):
    last_at = func.max(Solution.created_at)
    rows = session.execute(
        select(
            SheetAttempt,
            Account,
            last_at,
            func.count(),
            func.sum(Solution.points),
            func.sum(Task.max_points),
        )
        .join(Account, Account.id == SheetAttempt.account_id)
        .join(Solution, Solution.sheet_attempt_id == SheetAttempt.id)
        .join(Task, Task.id == Solution.task_id)
        .where(SheetAttempt.finished_at.is_(None))
        .group_by(SheetAttempt.id, Account.id)
        .order_by(last_at.desc())
    ).all()
    return [
        {
            **sheet_info(session, attempt),
            "student": student.label,
            "started_at": attempt.started_at.isoformat(),
            "last_at": last.isoformat(),
            "checked": checked,
            "points": points,
            "checked_points": checked_points,
        }
        for attempt, student, last, checked, points, checked_points in rows
    ]


def solved_tasks(session: Session, condition) -> list[dict]:
    rows = session.execute(
        select(Solution, Task, Topic.name, SourceKind.name, Exam.code)
        .join(Task, Task.id == Solution.task_id)
        .join(Topic, Topic.id == Task.topic_id)
        .join(SourceKind, SourceKind.id == Task.source_kind_id)
        .join(Exam, Exam.id == Task.exam_id)
        .where(condition)
        .order_by(Solution.created_at.desc(), Solution.id.desc())
        .limit(HISTORY_LIMIT)
    ).all()
    return [
        {
            "id": solution.id,
            "solved_at": solution.created_at.isoformat(),
            "mode": solution.mode,
            "exam": exam,
            "task_id": task.id,
            "topic_name": topic,
            "source": source,
            "year": task.year,
            "month": task.month,
            "formula": task.formula,
            "number": task.number,
            "subnumber": task.subnumber,
            "answer_format": task.answer_format,
            "answer": solution.answer,
            "answers": (solution.open_answer or {}).get("answers"),
            **sent_as(solution),
            "points": solution.points,
            "max_points": task.max_points,
            "seconds": solution.seconds,
        }
        for solution, task, topic, source, exam in rows
    ]


@router.get("/sheets/{attempt_id}")
def started_sheet(attempt_id: int, session: Session = Depends(get_session)):
    if session.get(SheetAttempt, attempt_id) is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego arkusza."])
    return solved_tasks(session, Solution.sheet_attempt_id == attempt_id)


@router.get("/students/{account_id}")
def student_history(account_id: int, session: Session = Depends(get_session)):
    if session.get(Account, account_id) is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego ucznia."])
    return solved_tasks(session, Solution.account_id == account_id)
