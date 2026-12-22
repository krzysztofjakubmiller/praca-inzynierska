from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Exam, SourceKind, Task, Topic
from app.practice import CLOSED_FORMATS
from app.sheet_catalog import FULL_POINTS

# Analiza arkuszy pokazuje tylko punkty i numery zadań, bez treści, więc jest otwarta także bez
# hasła dostępu.
router = APIRouter(prefix="/api/analiza")

# Progi lat ma tylko matura podstawowa. E8 i rozszerzenie biorą wszystkie arkusze, każdy
# z pełną wagą. Zestawienia liczy przeglądarka, a stąd bierze tylko wartości początkowe.
# Arkusze podstawy sprzed 2023 są pisane pod starą podstawę programową, więc nie wchodzą do
# analizy.
FIRST_YEAR = {"matura-podstawowa": 2023}
# Od 2025 matura podstawowa ma nową formę i te arkusze liczą się w pełni. Starsze dostają
# wspólną wagę, którą uczeń może zmienić suwakiem.
FULL_WEIGHT_FROM = {"matura-podstawowa": 2025}
OLDER_WEIGHT = 0.5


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
    # Niesprawdzone zadania też wchodzą: analiza bierze z nich tylko temat, punkty i arkusz,
    # a te pochodzą z importu i przy sprawdzaniu rzadko się zmieniają.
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
            Task.review_status,
        )
        .join(SourceKind, SourceKind.id == Task.source_kind_id)
        .where(
            Task.exam_id == exam_id,
            Task.year >= FIRST_YEAR.get(exam_code, 0),
        )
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
                "checked": task.review_status == "sprawdzone",
            }
            for task in tasks
        ],
        "params": {
            "full_points": FULL_POINTS[exam_code],
            # 0, czyli każdy rok liczy się w pełni, a suwak wagi znika.
            "full_weight_from": FULL_WEIGHT_FROM.get(exam_code, 0),
            "older_weight": OLDER_WEIGHT,
        },
    }
