from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Exam, SourceKind, Task, Topic
from app.practice import CLOSED_FORMATS

# Analiza arkuszy pokazuje tylko punkty i numery zadań, bez treści, więc jest otwarta także bez
# hasła dostępu.
router = APIRouter(prefix="/api/analiza")

# Parametry wzoru na opłacalność tematu. Zestawienia liczy przeglądarka, bo zmieniają się razem
# z filtrami i wagami, a stąd bierze tylko wartości początkowe.
# Arkusze od 2025 mają nową formułę, a starsze niż 2023 są najmniej podobne do obecnych.
def year_weight(year: int) -> float:
    if year >= 2025:
        return 2
    if year >= 2023:
        return 1
    return 0.5


# Łagodzenie trudności: 0 liczy czas nauki w pełni, 1 pomija go całkiem.
SOFTENING = 0.5
# Szacowany czas nauki tematu w godzinach. Temat bez wpisu dostaje średnią z wpisanych,
# więc nie traci ani nie zyskuje na trudności.
HOURS = {
    "matura-podstawowa": {
        "potegi": 1,
        "logarytmy": 1,
        "procenty": 1,
        "wartosc-bezwzgledna": 0.5,
        "rownania-nierownosci": 1.5,
        "funkcja-liniowa": 1.5,
        "uklad-rownan": 1,
        "funkcja-kwadratowa": 3,
        "optymalizacja": 3,
        "wielomiany": 1,
        "wykresy": 2,
        "ciagi": 1.5,
        "trygonometria": 1,
        "planimetria": 1.5,
        "stereometria": 2.5,
        "geometria-analityczna": 1,
        "statystyka": 0.5,
        "kombinatoryka": 1,
        "rachunek-prawdopodobienstwa": 0.5,
        "dowody-algebra": 1.5,
    },
}


@router.get("/{exam_code}")
def analysis(exam_code: str, session: Session = Depends(get_session)):
    exam_id = session.scalar(select(Exam.id).where(Exam.code == exam_code))
    if exam_id is None:
        raise HTTPException(status_code=404, detail=["nie ma takiego egzaminu"])

    topics = session.execute(
        select(Topic.id, Topic.code, Topic.name)
        .where(Topic.exam_id == exam_id)
        .order_by(Topic.number)
    ).all()
    kinds = session.execute(
        select(SourceKind.code, SourceKind.name).where(SourceKind.exam_id == exam_id)
    ).all()
    # Kilkaset wierszy, więc przeglądarka dostaje wszystkie zadania i sama je grupuje.
    tasks = session.execute(
        select(
            Task.id,
            Task.topic_id,
            SourceKind.code,
            Task.year,
            Task.month,
            Task.number,
            Task.subnumber,
            Task.max_points,
            Task.answer_format,
        )
        .join(SourceKind, SourceKind.id == Task.source_kind_id)
        .where(Task.exam_id == exam_id, Task.review_status == "sprawdzone")
    ).all()

    return {
        "topics": [{"id": id, "code": code, "name": name} for id, code, name in topics],
        "kinds": [{"code": code, "name": name} for code, name in kinds],
        "tasks": [
            {
                "id": task.id,
                "topic_id": task.topic_id,
                "kind": task.code,
                "year": task.year,
                "month": task.month,
                "number": task.number,
                "subnumber": task.subnumber,
                "points": task.max_points,
                "closed": task.answer_format in CLOSED_FORMATS,
            }
            for task in tasks
        ],
        "params": {
            "year_weights": {year: year_weight(year) for year in sorted({task.year for task in tasks})},
            "softening": SOFTENING,
            "hours": HOURS.get(exam_code, {}),
        },
    }
