from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Exam, SourceKind, Task, Topic
from app.sheet_catalog import FULL_POINTS

# Analiza arkuszy pokazuje tylko punkty i numery zadań, bez treści, więc jest otwarta także bez
# hasła dostępu.
router = APIRouter(prefix="/api/analiza")

# Progi lat ma tylko matura podstawowa. E8 i rozszerzenie biorą wszystkie arkusze, każdy
# z pełną wagą.
# Arkusze podstawy sprzed 2023 są pisane pod starą podstawę programową, więc nie wchodzą do
# analizy.
FIRST_YEAR = {"matura-podstawowa": 2023}
# Od 2025 matura podstawowa ma nową formę i te arkusze liczą się w pełni, starsze w połowie.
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
    # Kilkaset wierszy, więc przeglądarka dostaje wszystkie zadania i sama je grupuje.
    tasks = session.execute(
        select(
            Task.topic_id,
            SourceKind.code,
            Task.year,
            Task.month,
            Task.max_points,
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
                "topic_id": task.topic_id,
                "kind": task.code,
                "year": task.year,
                "month": task.month,
                "points": task.max_points,
            }
            for task in tasks
        ],
        "params": {
            "full_points": FULL_POINTS[exam_code],
            # 0, czyli każdy rok liczy się w pełni.
            "full_weight_from": FULL_WEIGHT_FROM.get(exam_code, 0),
            "older_weight": OLDER_WEIGHT,
        },
    }
