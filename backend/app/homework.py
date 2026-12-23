from datetime import UTC, date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app import practice, sheets, theory
from app.accounts import current_account
from app.db import get_session
from app.models import (
    Account,
    Exam,
    Homework,
    SheetAttempt,
    SheetComposition,
    Solution,
    SourceKind,
    Task,
    Topic,
)
from app.profile import READY_FOR_STUDENT
from app.sheet_catalog import ExamCode, sheet_minutes
from app.sheet_compositions import edition_item, edition_key
from app.tutors import current_tutor, tutor_student

router = APIRouter(prefix="/api")

STUDENT_HOMEWORK = "/tutor/students/{student_id}/homework"


class HomeworkIn(BaseModel):
    exam: ExamCode
    kind: Literal["notatka", "temat", "zadania", "arkusz"]
    item_key: str
    task_count: int | None = Field(default=None, ge=1)
    task_ids: list[int] = []
    message: str = Field(default="", max_length=500)
    due_at: date | None = None


class TutorSheetIn(BaseModel):
    exam: ExamCode
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    # W kolejności, w jakiej zadania mają stać w arkuszu.
    task_ids: list[int] = Field(min_length=1, max_length=60)


def is_whole_topic(work: Homework) -> bool:
    return work.kind == "temat" and work.task_count is None


def note_view(session: Session, student: Account, work: Homework) -> dict:
    topic, _, slug = work.item_key.partition("/")
    _, key, note = theory.find_note(work.exam, topic, slug)
    # Zrobionego ćwiczenia nie da się powtórzyć, więc liczą się też te sprzed zadania pracy.
    summary = theory.note_summary(key, note, theory.done_keys(session, student))
    return {
        "title": note.title,
        "done": summary["done"],
        "total": summary["exercises"],
        "finished": summary["done"] == summary["exercises"],
    }


# Zadania z tematu rozwiązane od zadania pracy: id i czy choć raz było za pełne punkty. Bez
# arkuszy, bo te zadaje się osobno. Przy całym temacie liczą się też zadania zrobione wcześniej.
def solved_tasks(session: Session, student: Account, work: Homework) -> dict[int, bool]:
    since = [] if is_whole_topic(work) else [Solution.created_at >= work.created_at]
    rows = session.execute(
        select(Solution.task_id, func.bool_or(Solution.points >= Task.max_points))
        .join(Task, Task.id == Solution.task_id)
        .join(Topic, Topic.id == Task.topic_id)
        .join(Exam, Exam.id == Topic.exam_id)
        .where(
            Solution.account_id == student.id,
            *since,
            Solution.mode != "arkusz",
            Exam.code == work.exam,
            Topic.code == work.item_key,
        )
        .group_by(Solution.task_id)
    )
    return {task_id: correct for task_id, correct in rows}


def topic_view(session: Session, student: Account, work: Homework) -> dict:
    found = practice.tasks_in_topic(work.exam, work.item_key, student, session)
    solved = solved_tasks(session, student, work)
    total = work.task_count
    if is_whole_topic(work):
        # Zadanie zrobione, a potem ukryte, nie może zastąpić innego z tematu.
        available = {task["id"] for task in found["tasks"]}
        solved = {task_id: solved[task_id] for task_id in solved.keys() & available}
        total = len(available)
    return {
        "title": found["topic"]["name"],
        "done": len(solved),
        "correct": sum(solved.values()),
        "total": total,
        "finished": len(solved) >= total,
    }


def tasks_view(session: Session, student: Account, work: Homework) -> dict:
    found = practice.tasks_in_topic(work.exam, work.item_key, student, session)
    chosen = [task for task in found["tasks"] if task["id"] in work.task_ids]
    if not chosen:
        raise HTTPException(status_code=404, detail=["Nie ma takich zadań."])
    solved = solved_tasks(session, student, work)
    tasks = [
        {
            "id": task["id"],
            "number": f"{found['topic']['number']}.{task['number_in_topic']}",
            "done": task["id"] in solved,
            "correct": solved.get(task["id"], False),
        }
        for task in chosen
    ]
    done = sum(task["done"] for task in tasks)
    return {
        "title": found["topic"]["name"],
        "tasks": tasks,
        "done": done,
        "correct": sum(task["correct"] for task in tasks),
        "total": len(tasks),
        "finished": done == len(tasks),
    }


# Warianty zapisane przez ucznia są tylko jego, więc nie da się ich zadać.
def find_sheet(session: Session, student: Account, work: Homework) -> dict:
    available = sheets.list_sheets(work.exam, student, session)
    available += sheets.list_check_sheets(work.exam, student, session)
    for sheet in available:
        if sheet["key"] == work.item_key and not sheet.get("variant_of"):
            return sheet
    raise HTTPException(status_code=404, detail=["Nie ma takiego arkusza."])


# Zapytanie o podejścia ucznia do zadanego arkusza.
def sheet_attempts(student: Account, work: Homework, sheet: dict):
    query = (
        select(SheetAttempt)
        .join(Exam, Exam.id == SheetAttempt.exam_id)
        .where(
            SheetAttempt.account_id == student.id,
            Exam.code == work.exam,
            SheetAttempt.sheet_variant_id.is_(None),
        )
    )
    # Arkusz ułożony w panelu ma tytuł, a arkusz CKE rozpoznaje się po źródle i dacie.
    if "title" in sheet:
        return query.where(SheetAttempt.composition_key == work.item_key)
    return query.join(SourceKind, SourceKind.id == SheetAttempt.source_kind_id).where(
        SourceKind.name == sheet["source"],
        SheetAttempt.year == sheet["year"],
        SheetAttempt.month == sheet["month"],
        SheetAttempt.formula == sheet["formula"],
        SheetAttempt.composition_key.is_(None),
    )


def sheet_view(session: Session, student: Account, work: Homework) -> dict:
    sheet = find_sheet(session, student, work)
    attempts = sheet_attempts(student, work, sheet)
    handed_in = session.scalar(
        attempts.where(SheetAttempt.finished_at >= work.created_at)
        .order_by(SheetAttempt.finished_at.desc())
        .limit(1)
    )
    if handed_in:
        points = sheets.final_points(session, [handed_in])[handed_in.id]
        result = {"id": handed_in.id, "points": points, "max_points": sheet["points"]}
        return {"sheet": sheet, "result": result, "finished": True}
    # Uczeń wraca zawsze do ostatniego podejścia, więc starsze nieoddane się nie liczy.
    latest = session.scalar(attempts.order_by(SheetAttempt.id.desc()).limit(1))
    if latest is None or latest.finished_at:
        return {"sheet": sheet}
    solved = sheets.started_solutions(session, latest)
    return {
        "sheet": sheet,
        "done": len(solved),
        "correct": sum(solution.points >= task.max_points for solution, task in solved),
        "total": sheet["tasks"],
    }


VIEWS = {"notatka": note_view, "temat": topic_view, "zadania": tasks_view, "arkusz": sheet_view}


def homework_view(session: Session, student: Account, work: Homework) -> dict:
    view = {
        "id": work.id,
        "exam": work.exam,
        "kind": work.kind,
        "item_key": work.item_key,
        "whole_topic": is_whole_topic(work),
        "message": work.message,
        "due_at": work.due_at.isoformat() if work.due_at else None,
        "created_at": work.created_at.isoformat(),
        "available": True,
        "title": None,
        "sheet": None,
        "tasks": [],
        "done": 0,
        "correct": None,
        "total": None,
        "finished": False,
        "result": None,
    }
    try:
        return view | VIEWS[work.kind](session, student, work)
    except HTTPException:
        # Notatka, temat albo arkusz mogły zniknąć z aplikacji już po zadaniu pracy.
        return view | {"available": False}


# Tylko prace od obecnego korepetytora: po zmianie poprzednie znikają u obu stron.
def homework_list(session: Session, student: Account) -> list[dict]:
    works = session.scalars(
        select(Homework)
        .where(Homework.account_id == student.id, Homework.tutor_id == student.tutor_id)
        .order_by(Homework.due_at.nulls_last(), Homework.id)
    )
    return [homework_view(session, student, work) for work in works]


# Sprawdza, czy uczeń może dostać tę rzecz, i zwraca pola pracy do zapisania.
def homework_fields(session: Session, student: Account, body: HomeworkIn) -> dict:
    if body.kind == "notatka":
        topic, _, slug = body.item_key.partition("/")
        theory.find_note(body.exam, topic, slug)
    elif body.kind == "arkusz":
        find_sheet(session, student, body)
    else:
        found = practice.tasks_in_topic(body.exam, body.item_key, student, session)["tasks"]
        if body.kind == "temat" and body.task_count and body.task_count > len(found):
            raise HTTPException(
                status_code=422, detail=[f"Liczba zadań musi być od 1 do {len(found)}."]
            )
        if body.kind == "zadania" and (
            not body.task_ids or not set(body.task_ids) <= {task["id"] for task in found}
        ):
            raise HTTPException(status_code=422, detail=["Wybierz zadania z tego tematu."])
    return {
        "exam": body.exam,
        "kind": body.kind,
        "item_key": body.item_key,
        "task_count": body.task_count if body.kind == "temat" else None,
        "task_ids": body.task_ids if body.kind == "zadania" else [],
        "message": body.message.strip() or None,
        "due_at": body.due_at,
    }


def tutor_work(session: Session, tutor: Account, student: Account, homework_id: int) -> Homework:
    work = session.get(Homework, homework_id)
    if work is None or (work.account_id, work.tutor_id) != (student.id, tutor.id):
        raise HTTPException(status_code=404, detail=["Nie ma takiej pracy domowej."])
    return work


@router.get("/homework")
def my_homework(
    account: Account = Depends(current_account), session: Session = Depends(get_session)
):
    # Liczba dobrych odpowiedzi w nieoddanym arkuszu zdradzałaby wynik niesprawdzonych zadań.
    return [
        work | {"correct": None} if work["kind"] == "arkusz" else work
        for work in homework_list(session, account)
    ]


@router.post("/homework/seen", status_code=204)
def mark_homework_seen(
    account: Account = Depends(current_account), session: Session = Depends(get_session)
):
    session.execute(
        update(Homework)
        .where(Homework.account_id == account.id, Homework.seen_at.is_(None))
        .values(seen_at=func.now())
    )
    session.commit()


@router.get(STUDENT_HOMEWORK)
def student_homework(
    student_id: int,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    return homework_list(session, tutor_student(session, tutor, student_id))


@router.post(STUDENT_HOMEWORK)
def assign_homework(
    student_id: int,
    body: HomeworkIn,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    student = tutor_student(session, tutor, student_id)
    fields = homework_fields(session, student, body)
    session.add(Homework(account_id=student.id, tutor_id=tutor.id, **fields))
    session.commit()
    return homework_list(session, student)


# Dzień zadania zostaje, więc zmiana terminu nie zeruje postępu ucznia.
@router.put(STUDENT_HOMEWORK + "/{homework_id}")
def change_homework(
    student_id: int,
    homework_id: int,
    body: HomeworkIn,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    student = tutor_student(session, tutor, student_id)
    work = tutor_work(session, tutor, student, homework_id)
    for field, value in homework_fields(session, student, body).items():
        setattr(work, field, value)
    session.commit()
    return homework_list(session, student)


@router.delete(STUDENT_HOMEWORK + "/{homework_id}")
def remove_homework(
    student_id: int,
    homework_id: int,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    student = tutor_student(session, tutor, student_id)
    session.delete(tutor_work(session, tutor, student, homework_id))
    session.commit()
    return homework_list(session, student)


@router.get("/tutor/sheets")
def tutor_sheets(tutor: Account = Depends(current_tutor), session: Session = Depends(get_session)):
    entries = session.scalars(
        select(SheetComposition)
        .where(SheetComposition.tutor_id == tutor.id)
        .order_by(SheetComposition.id.desc())
    )
    sheets_view = []
    for entry in entries:
        tasks = [item["task"] for item in entry.editions["dom"]]
        points = sum(task["max_points"] for task in tasks)
        sheets_view.append(
            {
                "id": entry.id,
                "key": edition_key(entry, "dom"),
                "exam": entry.exam,
                "title": entry.title,
                "tasks": len(tasks),
                "points": points,
                "minutes": sheet_minutes(entry.exam, points),
            }
        )
    return sheets_view


# Klucz do wydruku arkusza tylko dla korepetytora: uczeń mógłby go pobrać w trakcie arkusza.
@router.get("/tutor/sheets/{exam}/{key}/answers")
def sheet_answers(
    exam: ExamCode,
    key: str,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    return sheets.sheet_keys(session, exam, key, tutor)


# Arkusz trzyma kopię zadań, więc późniejsza poprawka zadania nie zmienia oddanych podejść.
@router.post("/tutor/sheets")
def add_tutor_sheet(
    body: TutorSheetIn,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    found = {
        task.id: task
        for task in session.scalars(
            select(Task)
            .join(Exam, Exam.id == Task.exam_id)
            .where(Exam.code == body.exam, Task.id.in_(body.task_ids), READY_FOR_STUDENT)
        )
    }
    if len(found) != len(body.task_ids):
        raise HTTPException(status_code=422, detail=["Wybierz różne zadania z tego egzaminu."])
    items = [
        edition_item(session, found[task_id], None, number)
        for number, task_id in enumerate(body.task_ids, start=1)
    ]
    session.add(
        SheetComposition(
            exam=body.exam,
            title=body.title,
            selection={"task_ids": body.task_ids},
            editions={"dom": items},
            approved_at=datetime.now(UTC),
            tutor_id=tutor.id,
        )
    )
    session.commit()
    return tutor_sheets(tutor, session)


@router.delete("/tutor/sheets/{sheet_id}")
def remove_tutor_sheet(
    sheet_id: int,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    entry = session.get(SheetComposition, sheet_id)
    if entry is None or entry.tutor_id != tutor.id:
        raise HTTPException(status_code=404, detail=["Nie ma takiego arkusza."])
    # Podejście ucznia czyta z arkusza treść zadań i klucz.
    used = select(SheetAttempt.id).where(SheetAttempt.composition_key == edition_key(entry, "dom"))
    if session.scalar(used.limit(1)):
        raise HTTPException(
            status_code=409, detail=["Uczeń już rozwiązywał ten arkusz, więc nie można go usunąć."]
        )
    session.delete(entry)
    session.commit()
    return tutor_sheets(tutor, session)
