from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Exam, SourceKind, Task, Topic

# Analiza arkuszy pokazuje tylko liczby punktów z tematów, bez treści zadań, więc jest otwarta
# także bez hasła dostępu.
router = APIRouter(prefix="/api/analiza")

# Parametry wzoru na opłacalność tematu. Ranking liczy przeglądarka, bo zmienia się razem
# z filtrami, a stąd bierze tylko te wartości.
RECENT_YEARS = 2
RECENT_WEIGHT = 2
# Łagodzenie trudności: 0 liczy czas nauki w pełni, 1 pomija go całkiem.
SOFTENING = 0.5
# Szacowany czas nauki tematu w godzinach. Temat bez wpisu dostaje średnią z wpisanych,
# więc nie traci ani nie zyskuje na trudności.
HOURS = {
    "matura-podstawowa": {
        "logarytmy": 1,
        "procenty": 1,
        "wartosc-bezwzgledna": 0.5,
        "rownania-nierownosci": 1.5,
        "uklad-rownan": 1,
        "funkcja-kwadratowa": 3,
        "optymalizacja": 3,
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
    rows = session.execute(
        select(
            Task.topic_id,
            SourceKind.code,
            Task.year,
            Task.month,
            func.count(),
            func.sum(Task.max_points),
        )
        .join(SourceKind, SourceKind.id == Task.source_kind_id)
        .where(Task.exam_id == exam_id, Task.review_status == "sprawdzone")
        .group_by(Task.topic_id, SourceKind.code, Task.year, Task.month)
    ).all()

    return {
        "topics": [{"id": id, "code": code, "name": name} for id, code, name in topics],
        "kinds": [{"code": code, "name": name} for code, name in kinds],
        "cells": [
            {
                "topic_id": topic_id,
                "kind": kind,
                "year": year,
                "month": month,
                "tasks": tasks,
                "points": points,
            }
            for topic_id, kind, year, month, tasks, points in rows
        ],
        "params": {
            "recent_years": RECENT_YEARS,
            "recent_weight": RECENT_WEIGHT,
            "softening": SOFTENING,
            "hours": HOURS.get(exam_code, {}),
        },
    }
