import re
from datetime import UTC, datetime
from random import Random
from typing import Annotated, Literal
from zlib import crc32

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.access import require_admin
from app.db import get_session
from app.equivalence import Unreadable
from app.models import (
    Account, Exam, SheetAttempt, SheetComposition, SheetVariant, Solution, SourceKind, Task,
    TaskTemplate, Topic,
)
from app.practice import answer_key, task_for_student
from app.sheet_catalog import FULL_POINTS, SOURCE_SHEETS, ExamCode, sheet_key, sheet_minutes
from app.variants import checked_template, is_variant, pick_variant, task_with_variant

router = APIRouter(
    prefix="/api/panel/sheet-compositions", dependencies=[Depends(require_admin)]
)
Edition = Literal["dom", "lekcja"]
EDITIONS = {"dom": "do domu", "lekcja": "na lekcję"}
Seed = Annotated[int, Field(ge=0, le=2**32 - 1)]


class CompositionIn(BaseModel):
    exam: ExamCode
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    sources: list[str] = Field(min_length=1, max_length=3)
    task_ids: list[int] = Field(default_factory=list, max_length=100)
    whole: bool = False
    shuffle: bool = False
    # Bez wersji na lekcję skład nie potrzebuje szablonów wariantów.
    lesson: bool = True
    seed: Seed


class DrawIn(BaseModel):
    exam: ExamCode
    sources: list[str] = Field(min_length=1, max_length=3)
    points: int = Field(ge=1, le=50)
    seed: Seed


def source_rows(session: Session, exam: str):
    groups = {key: [] for key in SOURCE_SHEETS[exam]}
    rows = session.execute(
        select(Task, SourceKind.code, Topic.name, TaskTemplate.review_status)
        .join(Exam, Exam.id == Task.exam_id)
        .join(SourceKind, SourceKind.id == Task.source_kind_id)
        .join(Topic, Topic.id == Task.topic_id)
        .outerjoin(TaskTemplate, TaskTemplate.task_id == Task.id)
        .where(
            Exam.code == exam,
            Task.year.in_((2025, 2026)),
            Task.month.in_((5, 12)),
            Task.formula == 2023,
        )
        .order_by(Task.number, Task.subnumber.nulls_first())
    ).all()
    for task, source, topic, template in rows:
        key = sheet_key(source, task.year, task.month, task.formula)
        if key in groups:
            groups[key].append((task, topic, template))
    return groups


def task_problems(task: Task, template: str | None, lesson: bool = True) -> list[str]:
    problems = []
    if task.review_status != "sprawdzone":
        problems.append("Zadanie czeka na sprawdzenie")
    if not task.answer:
        problems.append("Brak klucza odpowiedzi")
    if task.answer_format == "otwarte" and task.scoring is None:
        problems.append("Brak zasad oceniania")
    if lesson and template not in ("sprawdzone", "bez-wariantu"):
        problems.append("Szablon czeka na sprawdzenie" if template else "Brak szablonu wariantu")
    return problems


def source_problems(exam: str, rows: list) -> list[str]:
    if not rows:
        return ["Brak zadań w bazie"]
    points = sum(task.max_points for task, _, _ in rows)
    numbers = {task.number for task, _, _ in rows}
    missing = sorted(set(range(1, max(numbers) + 1)) - numbers)
    problems = []
    if points != FULL_POINTS[exam]:
        problems.append(f"W bazie {points} z {FULL_POINTS[exam]} pkt")
    if missing:
        problems.append("Brak zadań nr " + ", ".join(map(str, missing)))
    return problems


@router.get("/sources/{exam}")
def catalog(exam: ExamCode, session: Session = Depends(get_session)):
    return [
        {
            "key": key,
            "problems": source_problems(exam, rows),
            "tasks": [
                {
                    "id": task.id,
                    "number": task.number,
                    "subnumber": task.subnumber,
                    "topic": topic,
                    "points": task.max_points,
                    "problems": task_problems(task, template),
                    "without_variant": template == "bez-wariantu",
                }
                for task, topic, template in rows
            ],
        }
        for key, rows in source_rows(session, exam).items()
    ]


def selected_sources(groups: dict, keys: list[str]) -> dict:
    if len(set(keys)) != len(keys) or not set(keys) <= groups.keys():
        raise HTTPException(422, detail=["Wybierz różne źródła z tego egzaminu."])
    return {key: groups[key] for key in keys}


@router.post("/draw")
def draw(body: DrawIn, session: Session = Depends(get_session)):
    groups = selected_sources(source_rows(session, body.exam), body.sources)
    if body.points < len(groups) or body.points > FULL_POINTS[body.exam]:
        raise HTTPException(422, detail=["Suma punktów nie pasuje do wybranych źródeł."])
    if any(not rows for rows in groups.values()):
        raise HTTPException(422, detail=["Brak zadań w co najmniej jednym wybranym źródle."])
    candidates = [
        (task.id, task.max_points, 1 << index, not task_problems(task, template))
        for index, rows in enumerate(groups.values())
        for task, _, template in rows
    ]
    Random(body.seed).shuffle(candidates)
    # Suma i maska źródeł. Przy tym samym wyniku pierwszeństwo ma większa liczba gotowych punktów.
    options: dict[tuple[int, int], tuple[int, list[int]]] = {(0, 0): (0, [])}
    for task_id, points, source, ready in candidates:
        for (total, sources), (ready_points, ids) in list(options.items()):
            target = (total + points, sources | source)
            score = ready_points + (points if ready else 0)
            if target[0] <= body.points and score > options.get(target, (-1, []))[0]:
                options[target] = (score, ids + [task_id])
    match = options.get((body.points, (1 << len(groups)) - 1))
    if match is None:
        raise HTTPException(422, detail=["Nie ma składu o tej punktacji ze wszystkich źródeł."])
    return {"task_ids": match[1]}


def composition_rows(session: Session, body: CompositionIn):
    groups = selected_sources(source_rows(session, body.exam), body.sources)
    if body.whole:
        if len(groups) != 1 or body.task_ids:
            raise HTTPException(422, detail=["Cały arkusz wymaga jednego źródła."])
        rows = next(iter(groups.values()))
        return rows, source_problems(body.exam, rows)

    by_id = {
        task.id: (key, (task, topic, template))
        for key, rows in groups.items()
        for task, topic, template in rows
    }
    if len(set(body.task_ids)) != len(body.task_ids):
        raise HTTPException(422, detail=["Zadanie może wystąpić w składzie tylko raz."])
    missing = set(body.task_ids) - by_id.keys()
    rows = [by_id[task_id][1] for task_id in body.task_ids if task_id in by_id]
    problems = [
        f"Zadanie {task_id} nie należy do wybranych źródeł lub zostało usunięte"
        for task_id in sorted(missing)
    ]
    represented = {by_id[task.id][0] for task, _, _ in rows}
    problems.extend(f"Brak zadania ze źródła {key}" for key in groups if key not in represented)
    if sum(task.max_points for task, _, _ in rows) > FULL_POINTS[body.exam]:
        problems.append(f"Skład przekracza {FULL_POINTS[body.exam]} pkt")
    return rows, problems


def edition_item(
    session: Session, task: Task, variant: dict | None, number: int | None
) -> dict:
    shown = task_with_variant(session, task, variant) if variant is not None else task
    view = task_for_student(session, shown)
    view.update(variant=variant, number_in_topic=None, studied=False)
    if number is not None:
        view.update(number=number, subnumber=None)
    grading = {
        field: getattr(shown, field)
        for field in (
            "exam_id", "source_kind_id", "topic_id", "year", "month", "formula", "number",
            "subnumber", "content", "answer_format", "choices", "connector", "figures",
            "max_points", "scoring", "solutions", "specific_difficulties", "dyscalculia",
        )
    }
    if variant is not None:
        grading.update(solutions=None, specific_difficulties=None, dyscalculia=None)
    return {"task": view, "key": answer_key(shown), "grading": grading}


def prepare(session: Session, body: CompositionIn) -> tuple[dict | None, list[str]]:
    rows, problems = composition_rows(session, body)
    for task, _, template in rows:
        ref = f"{task.year}/{task.month:02d} zad. {task.number}"
        if task.subnumber is not None:
            ref += f".{task.subnumber}"
        problems.extend(f"{ref} · {problem}" for problem in task_problems(task, template, body.lesson))
    if problems:
        return None, problems

    original = [task for task, _, _ in rows]
    home_items = [
        edition_item(session, task, None, None if body.whole else index)
        for index, task in enumerate(original, start=1)
    ]
    if not body.lesson:
        return {"dom": home_items}, []

    lesson = original[:]
    if body.shuffle:
        Random(body.seed).shuffle(lesson)
    without_variant = {task.id for task, _, template in rows if template == "bez-wariantu"}
    lesson_items = []
    for index, task in enumerate(lesson, start=1):
        try:
            variant = None
            if task.id not in without_variant:
                # Zmiana kolejności nie zmienia liczb danego zadania.
                variant = pick_variant(session, task, crc32(f"{body.seed}/{task.id}".encode()))
                if variant is None:
                    raise ValueError
            number = None if body.whole and not body.shuffle else index
            lesson_items.append(edition_item(session, task, variant, number))
        except (ValueError, Unreadable):
            number = str(task.number)
            if task.subnumber is not None:
                number += f".{task.subnumber}"
            problems.append(
                f"{task.year}/{task.month:02d} zad. {number} · Brak poprawnego wariantu dla tego ziarna"
            )
    if problems:
        return None, problems
    return {"dom": home_items, "lekcja": lesson_items}, []


def composition_summary(entry: SheetComposition) -> dict:
    return {
        "id": entry.id, "exam": entry.exam, "title": entry.title,
        "frozen": entry.editions is not None, "editions": list(entry.editions or []),
        "approved": entry.approved_at is not None,
    }


@router.get("")
def list_compositions(session: Session = Depends(get_session)):
    return [
        composition_summary(entry)
        for entry in session.scalars(
            select(SheetComposition)
            .where(SheetComposition.tutor_id.is_(None))
            .order_by(SheetComposition.id.desc())
        )
    ]


@router.post("", status_code=201)
def save_composition(body: CompositionIn, session: Session = Depends(get_session)):
    editions, problems = prepare(session, body)
    entry = SheetComposition(
        exam=body.exam, title=body.title, selection=body.model_dump(), editions=editions,
    )
    session.add(entry)
    session.flush()
    result = composition_summary(entry) | {"problems": problems}
    session.commit()
    return result


def get_composition(session: Session, composition_id: int) -> SheetComposition:
    entry = session.get(SheetComposition, composition_id)
    if entry is None or entry.tutor_id is not None:
        raise HTTPException(404, detail=["Nie ma takiego składu."])
    return entry


def saved_selection(session: Session, entry: SheetComposition) -> CompositionIn:
    body = CompositionIn.model_validate(entry.selection)
    # Gotowe składy mogą trafić na serwer wcześniej niż zadania z danego terminu.
    if "references" not in entry.selection:
        return body
    tasks = {}
    for key, rows in source_rows(session, entry.exam).items():
        for task, _, _ in rows:
            part = f".{task.subnumber}" if task.subnumber else ""
            tasks[key, f"{task.number}{part}"] = task
    points = dict.fromkeys(body.sources, 0)
    for source, number in entry.selection["references"]:
        task = tasks.get((source, number))
        if task is None:
            raise HTTPException(422, detail=[f"Brak zadania {number} z arkusza {source}"])
        points[source] += task.max_points
        body.task_ids.append(task.id)
    if set(points.values()) != {entry.selection["points_per_source"]}:
        raise HTTPException(422, detail=["Punktacja zadań w arkuszu zmieniła się."])
    return body


@router.get("/{composition_id}")
def composition_detail(composition_id: int, session: Session = Depends(get_session)):
    entry = get_composition(session, composition_id)
    problems = []
    selection = saved_selection(session, entry)
    if not entry.approved_at:
        editions, problems = prepare(session, selection)
        if entry.editions != editions:
            problems.append("Dane zmieniły się od zapisu. Zapisz nową wersję składu.")
    return composition_summary(entry) | {"selection": selection.model_dump(), "problems": problems}


@router.post("/{composition_id}/approve")
def approve(composition_id: int, session: Session = Depends(get_session)):
    entry = get_composition(session, composition_id)
    if entry.approved_at is None:
        editions, problems = prepare(session, saved_selection(session, entry))
        if problems:
            raise HTTPException(422, detail=problems)
        if entry.editions != editions:
            raise HTTPException(409, detail=["Dane zmieniły się od zapisu. Zapisz nową wersję."])
        entry.approved_at = datetime.now(UTC)
        session.commit()
    return composition_summary(entry)


def edition_key(entry: SheetComposition, edition: str) -> str:
    return f"zestaw-{entry.id}-{edition}"


# Zadania zestawu z liczbami wariantu ucznia. Szablon poprawiony po zapisaniu wariantu może nie
# znać już tych liczb; zadanie zostaje wtedy takie jak w zestawie.
def items_with_variant(session: Session, items: list, saved: SheetVariant) -> list:
    shown = []
    for item in items:
        view = item["task"]
        params = saved.params.get(str(view["id"]))
        task = session.get(Task, view["id"]) if params else None
        template = checked_template(session, task) if task else None
        if template and is_variant(template, params):
            item = edition_item(session, task, params, None)
            item["task"].update(number=view["number"], subnumber=view["subnumber"])
        shown.append(item)
    return shown


def load_edition(
    session: Session, exam: str, key: str, saved: SheetVariant | None = None
) -> tuple[SheetComposition, str, list]:
    match = re.fullmatch(r"zestaw-([1-9][0-9]{0,9})-(dom|lekcja)", key)
    if not match or int(match[1]) > 2**31 - 1:
        raise HTTPException(404, detail=["Nie ma takiego arkusza."])
    entry = session.get(SheetComposition, int(match[1]))
    if entry is None or entry.exam != exam or entry.approved_at is None:
        raise HTTPException(404, detail=["Nie ma takiego arkusza."])
    if match[2] not in entry.editions:
        raise HTTPException(404, detail=["Nie ma takiego arkusza."])
    items = entry.editions[match[2]]
    return entry, match[2], items_with_variant(session, items, saved) if saved else items


# Arkusz korepetytora otwiera tylko on i jego obecni uczniowie. Wyniki czyta się przez
# load_edition, więc po zmianie korepetytora uczeń dalej widzi swoje podejścia.
def can_open(entry: SheetComposition, account: Account) -> bool:
    return entry.tutor_id is None or entry.tutor_id in (account.tutor_id, account.id)


def open_edition(
    session: Session, exam: str, key: str, account: Account, saved: SheetVariant | None = None
) -> tuple[SheetComposition, str, list]:
    entry, edition, items = load_edition(session, exam, key, saved)
    if not can_open(entry, account):
        raise HTTPException(404, detail=["Nie ma takiego arkusza."])
    return entry, edition, items


def edition_info(entry: SheetComposition, edition: str) -> dict:
    first = entry.editions[edition][0]
    return {
        "key": edition_key(entry, edition),
        "title": f"{entry.title} · {EDITIONS[edition]}" if len(entry.editions) > 1 else entry.title,
        "source": first["task"]["source"],
        "year": first["grading"]["year"],
        "month": first["grading"]["month"],
        "formula": first["grading"]["formula"],
    }


def edition_view(entry: SheetComposition, edition: str, items: list, studied: set[str]) -> dict:
    tasks = [
        item["task"] | {"studied": item["task"]["topic"] in studied} for item in items
    ]
    points = sum(task["max_points"] for task in tasks)
    return edition_info(entry, edition) | {
        "minutes": sheet_minutes(entry.exam, points),
        "points": points, "full_points": points, "missing": [], "tasks": tasks,
    }


def edition_keys(items: list) -> list[dict]:
    return [{"task_id": item["task"]["id"], "key": item["key"]} for item in items]


def stored_task(item: dict) -> Task:
    return Task(id=item["task"]["id"], answer=item["key"], **item["grading"])


def task_from_solution(session: Session, solution: Solution | None) -> Task | None:
    if solution is None or solution.sheet_attempt_id is None:
        return None
    attempt = session.get(SheetAttempt, solution.sheet_attempt_id)
    if attempt.composition_key is None:
        return None
    exam = session.get(Exam, attempt.exam_id).code
    saved = session.get(SheetVariant, attempt.sheet_variant_id or 0)
    _, _, items = load_edition(session, exam, attempt.composition_key, saved)
    return stored_task(next(item for item in items if item["task"]["id"] == solution.task_id))


@router.get("/{composition_id}/preview/{edition}")
def preview(composition_id: int, edition: Edition, session: Session = Depends(get_session)):
    entry = get_composition(session, composition_id)
    with_key = edition == "lekcja" or entry.exam == "matura-podstawowa"
    if edition == "dom" and entry.editions is None:
        body = saved_selection(session, entry)
        rows, problems = composition_rows(session, body)
        if problems or not rows:
            raise HTTPException(422, detail=problems or ["Brak zadań do wydruku."])
        tasks = []
        for index, (task, _, _) in enumerate(rows, start=1):
            view = task_for_student(session, task)
            if not body.whole:
                view.update(number=index, subnumber=None)
            tasks.append(view | {"studied": False})
        points = sum(task["max_points"] for task in tasks)
        first = rows[0][0]
        return {
            "sheet": {
                "key": edition_key(entry, edition), "title": entry.title + " · do domu",
                "source": tasks[0]["source"], "year": first.year, "month": first.month,
                "formula": first.formula, "missing": [], "tasks": tasks,
                "points": points, "full_points": points, "minutes": sheet_minutes(entry.exam, points),
            },
            "answers": [
                {"task_id": task.id, "key": answer_key(task)}
                for task, _, _ in rows if task.answer
            ] if with_key else [],
        }
    if entry.editions is None or edition not in entry.editions:
        raise HTTPException(422, detail=["Wersje arkusza czekają na uzupełnienie braków."])
    return {
        "sheet": edition_view(entry, edition, entry.editions[edition], set()),
        "answers": edition_keys(entry.editions[edition]) if with_key else [],
    }
