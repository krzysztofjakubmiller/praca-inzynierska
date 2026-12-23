from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.access import require_admin
from app.db import get_session
from app.models import Account, Exam, SheetAttempt, Solution, SourceKind, Task, Topic
from app.practice import sent_as
from app.sheets import sheet_info, started_solutions

router = APIRouter(
    prefix="/api/panel/progress", dependencies=[Depends(require_admin)]
)

# Historia ucznia rośnie przez cały rok, a właściciela interesują ostatnie tygodnie.
HISTORY_LIMIT = 500


# Arkusze zaczęte i nieoddane, od ostatnio rozwiązywanego.
@router.get("/sheets")
def started_sheets(session: Session = Depends(get_session)):
    attempts = session.execute(
        select(SheetAttempt, Account)
        .join(Account, Account.id == SheetAttempt.account_id)
        .where(SheetAttempt.finished_at.is_(None))
    ).all()
    rows = []
    for attempt, student in attempts:
        solved = started_solutions(session, attempt)
        if solved:
            last = max(solution.created_at for solution, _ in solved)
            rows.append((last, attempt, student, solved))
    rows.sort(key=lambda row: row[0], reverse=True)
    return [
        {
            **sheet_info(session, attempt),
            "student": student.label,
            "started_at": attempt.started_at.isoformat(),
            "last_at": last.isoformat(),
            "done": len(solved),
            "points": sum(solution.points for solution, _ in solved),
            "done_points": sum(task.max_points for _, task in solved),
        }
        for last, attempt, student, solved in rows
    ]


def solved_tasks(session: Session, solutions: list[Solution]) -> list[dict]:
    tasks = session.execute(
        select(Task, Topic.name, SourceKind.name, Exam.code)
        .join(Topic, Topic.id == Task.topic_id)
        .join(SourceKind, SourceKind.id == Task.source_kind_id)
        .join(Exam, Exam.id == Task.exam_id)
        .where(Task.id.in_([solution.task_id for solution in solutions]))
    ).all()
    by_id = {row[0].id: row for row in tasks}
    rows = [(solution, *by_id[solution.task_id]) for solution in solutions]
    return [
        {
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
    attempt = session.get(SheetAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego arkusza."])
    solutions = [solution for solution, _ in started_solutions(session, attempt)]
    return solved_tasks(
        session, sorted(solutions, key=lambda solution: solution.created_at, reverse=True)
    )


@router.get("/students/{account_id}")
def student_history(account_id: int, session: Session = Depends(get_session)):
    if session.get(Account, account_id) is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego ucznia."])
    solutions = session.scalars(
        select(Solution)
        .where(Solution.account_id == account_id)
        .order_by(Solution.created_at.desc(), Solution.id.desc())
        .limit(HISTORY_LIMIT)
    )
    return solved_tasks(session, list(solutions))
