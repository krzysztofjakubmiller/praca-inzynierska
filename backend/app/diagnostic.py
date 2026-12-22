from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Exam, SourceKind, Task, Topic
from app.practice import answer_key, scored_points, task_for_student
from app.profile import READY_FOR_STUDENT
from app.sheet_catalog import ExamCode

router = APIRouter(prefix="/api/diagnostic")

# Arkusz diagnostyczny: 10 zadań zamkniętych ABCD, po jednym z tematów, które dają najwięcej
# punktów, od podstaw. Temat bez zadań zamkniętych (np. optymalizacja) odpada. Zadanie opisuje
# arkusz CKE, bo id lokalnie i na serwerze mogą się różnić: rodzaj, rok, formuła, numer,
# podpunkt. Na końcu średnia liczba punktów za temat w pełnych arkuszach.
SHEETS = {
    "matura-podstawowa": [
        ("maj", 2025, 2023, 29, None, 2.6),
        ("czerwiec", 2025, 2023, 2, None, 2.1),
        ("maj", 2023, 2023, 6, None, 4.1),
        ("maj", 2023, 2023, 12, 2, 4.0),
        ("maj", 2025, 2023, 24, None, 3.1),
        ("czerwiec", 2023, 2023, 17, None, 4.6),
        ("sierpien", 2025, 2023, 19, None, 2.3),
        ("maj", 2023, 2023, 14, None, 3.8),
        ("sierpien", 2025, 2023, 22, 1, 4.4),
        ("maj", 2025, 2023, 26, None, 4.6),
    ],
    # W formule 2023 rozszerzenie nie ma zadań zamkniętych, więc wszystkie są ze starszej.
    "matura-rozszerzona": [
        ("maj", 2025, 2015, 3, None, 4.2),
        ("maj", 2024, 2015, 2, None, 1.7),
        ("maj", 2025, 2015, 1, None, 5.5),
        ("maj", 2022, 2015, 1, None, 1.7),
        ("maj", 2023, 2015, 4, None, 1.1),
        ("maj", 2022, 2015, 4, None, 3.0),
        ("maj", 2020, 2015, 2, None, 3.4),
        ("maj", 2024, 2015, 1, None, 5.4),
        ("czerwiec", 2026, 2015, 2, None, 2.5),
        ("maj", 2023, 2015, 3, None, 7.0),
    ],
    "e8": [
        ("czerwiec", 2025, 2023, 7, None, 1.2),
        ("maj", 2025, 2023, 8, None, 1.0),
        ("maj", 2024, 2023, 9, None, 1.0),
        ("czerwiec", 2026, 2023, 3, None, 3.9),
        ("czerwiec", 2022, 2023, 9, None, 2.2),
        ("czerwiec", 2023, 2023, 11, None, 2.2),
        ("maj", 2022, 2023, 13, None, 1.8),
        ("czerwiec", 2026, 2023, 12, None, 2.4),
        ("maj", 2026, 2023, 13, None, 4.2),
        ("czerwiec", 2025, 2023, 13, None, 3.6),
    ],
}


class AnswersIn(BaseModel):
    # Po jednej odpowiedzi na zadanie; pusta to „Nie wiem”.
    answers: list[str]


def sheet_tasks(session: Session, exam: str) -> list[Task]:
    tasks = []
    for source, year, formula, number, subnumber, _ in SHEETS[exam]:
        task = session.scalar(
            select(Task)
            .join(Exam, Exam.id == Task.exam_id)
            .join(SourceKind, SourceKind.id == Task.source_kind_id)
            .where(
                Exam.code == exam,
                SourceKind.code == source,
                Task.year == year,
                Task.formula == formula,
                Task.number == number,
                Task.subnumber.is_not_distinct_from(subnumber),
                READY_FOR_STUDENT,
            )
        )
        if task is None:
            raise HTTPException(
                status_code=404, detail=["Arkusza diagnostycznego jeszcze nie ma w bazie."]
            )
        tasks.append(task)
    return tasks


@router.get("/{exam}")
def get_diagnostic(exam: ExamCode, session: Session = Depends(get_session)):
    return [task_for_student(session, task) for task in sheet_tasks(session, exam)]


# Wynik zostaje w przeglądarce ucznia. Na koncie nic się nie zapisuje, więc te zadania nie
# liczą się na mapie jako zrobione i nie wchodzą do powtórek.
@router.post("/{exam}")
def check_diagnostic(
    exam: ExamCode, body: AnswersIn, session: Session = Depends(get_session)
):
    tasks = sheet_tasks(session, exam)
    if len(body.answers) != len(tasks):
        raise HTTPException(status_code=422, detail=["Odpowiedz na wszystkie zadania."])
    results = []
    for task, given, (*_, exam_points) in zip(tasks, body.answers, SHEETS[exam]):
        if not given:
            result = "nie-wiem"
        else:
            result = "dobrze" if scored_points(task, given, None) else "zle"
        results.append(
            {
                "topic": session.get(Topic, task.topic_id).code,
                "result": result,
                "answer": answer_key(task),
                "exam_points": exam_points,
            }
        )
    return results
