from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, TypeAdapter, ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.access import require_admin
from app.db import get_session
from app.figures import Figure, figure_problems, figures_json, figures_with_points
from app.import_scoring import import_scoring
from app.import_tasks import (
    ImportRejected,
    TaskIn,
    describe,
    dyscalculia_json,
    import_tasks,
    parse_json,
    scoring_json,
    solutions_json,
    task_problems,
)
from app.models import Exam, SourceKind, Task, TaskTemplate, TemplateComment, Topic
from app.sheets import sheet_key

router = APIRouter(prefix="/api/panel", dependencies=[Depends(require_admin)])


class TaskUpdate(TaskIn):
    topic: str
    review_status: Literal["do-sprawdzenia", "sprawdzone"]


class TaskIds(BaseModel):
    ids: list[int]


class TopicChange(TaskIds):
    topic: str


class ImportText(BaseModel):
    text: str


def rejected(problems: list[str]) -> HTTPException:
    return HTTPException(status_code=422, detail=problems)


def load_task(session: Session, task_id: int) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=["nie ma takiego zadania"])
    return task


MONTHS = (
    "styczeń", "luty", "marzec", "kwiecień", "maj", "czerwiec",
    "lipiec", "sierpień", "wrzesień", "październik", "listopad", "grudzień",
)


# Maj, czerwiec i sierpień to nazwy terminów, także gdy egzamin przesunięto na inny miesiąc.
# Próbnych arkuszy bywa kilka w roku, więc tylko przy nich nazwa mówi, z którego miesiąca są.
def sheet_name(source: str, year: int, month: int, formula: int) -> str:
    when = f"{MONTHS[month - 1]} {year}" if source == "Próbny" else f"{year}"
    return f"{source} {when}, formuła {formula}"


# Arkusz ma w filtrze ten sam klucz co na stronie arkuszy, np. „maj-2026-5-2023”.
# Warunki zakładają, że zapytanie łączy już Task z SourceKind.
def sheet_conditions(key: str) -> tuple:
    parts = key.split("-")
    if len(parts) != 4 or not all(part.isdigit() for part in parts[1:]):
        raise rejected([f"Nie ma arkusza {key}."])
    source, year, month, formula = parts[0], *(int(part) for part in parts[1:])
    return (
        SourceKind.code == source,
        Task.year == year,
        Task.month == month,
        Task.formula == formula,
    )


def task_details(session: Session, task: Task) -> dict:
    return {
        "id": task.id,
        "exam": session.get(Exam, task.exam_id).code,
        "topic": session.get(Topic, task.topic_id).code,
        "source": session.get(SourceKind, task.source_kind_id).code,
        "year": task.year,
        "month": task.month,
        "formula": task.formula,
        "number": task.number,
        "subnumber": task.subnumber,
        "max_points": task.max_points,
        "content": task.content,
        "has_figure": task.has_figure,
        "answer_format": task.answer_format,
        "choices": task.choices,
        "connector": task.connector,
        "figures": task.figures,
        "answer": task.answer,
        "scoring": task.scoring,
        "solutions": task.solutions,
        "specific_difficulties": task.specific_difficulties,
        "dyscalculia": task.dyscalculia,
        "review_status": task.review_status,
        "read_method": task.read_method,
        "read_model": task.read_model,
        "ai_content": task.ai_content,
    }


# Hasło panelu sprawdza zależność routera, więc samo dojście tutaj znaczy, że jest dobre.
@router.get("/access", status_code=204)
def check_panel_access():
    pass


@router.get("/options")
def options(session: Session = Depends(get_session)):
    task_counts = dict(
        session.execute(select(Task.topic_id, func.count()).group_by(Task.topic_id)).all()
    )
    result = []
    for exam in session.scalars(select(Exam).order_by(Exam.id)):
        topics = session.scalars(select(Topic).where(Topic.exam_id == exam.id).order_by(Topic.id))
        sources = session.scalars(
            select(SourceKind).where(SourceKind.exam_id == exam.id).order_by(SourceKind.id)
        )
        sheets = session.execute(
            select(
                SourceKind.code, SourceKind.name, Task.year, Task.month, Task.formula, func.count()
            )
            .join(SourceKind, SourceKind.id == Task.source_kind_id)
            .where(Task.exam_id == exam.id)
            .group_by(SourceKind.id, Task.year, Task.month, Task.formula)
            .order_by(Task.year.desc(), Task.month.desc(), SourceKind.id, Task.formula.desc())
        )
        result.append(
            {
                "code": exam.code,
                "name": exam.name,
                "topics": [
                    {"code": topic.code, "name": topic.name, "tasks": task_counts.get(topic.id, 0)}
                    for topic in topics
                ],
                "sources": [{"code": source.code, "name": source.name} for source in sources],
                "sheets": [
                    {
                        "code": sheet_key(code, year, month, formula),
                        "name": sheet_name(name, year, month, formula),
                        "tasks": count,
                    }
                    for code, name, year, month, formula, count in sheets
                ],
            }
        )
    return result


@router.get("/tasks")
def list_tasks(
    exam: str | None = None,
    topic: str | None = None,
    status: str | None = None,
    has_figure: bool | None = None,
    # Zadania otwarte, którym brakuje zasad oceniania, więc nie trafiają jeszcze do ucznia.
    without_scoring: bool = False,
    # Status szablonu wariantów albo „brak” dla zadań bez szablonu.
    template: str | None = None,
    sheet: str | None = None,
    # Zadania z nieodhaczonymi komentarzami do szablonu (True) albo bez nich (False).
    commented: bool | None = None,
    session: Session = Depends(get_session),
):
    open_comments = (
        select(func.count())
        .where(TemplateComment.task_id == Task.id, TemplateComment.done.is_(False))
        .correlate(Task)
        .scalar_subquery()
    )
    query = (
        select(
            Task,
            Exam.code,
            Topic.name,
            SourceKind.name,
            TaskTemplate.review_status,
            open_comments,
        )
        .join(Exam, Task.exam_id == Exam.id)
        .join(Topic, Task.topic_id == Topic.id)
        .join(SourceKind, Task.source_kind_id == SourceKind.id)
        .outerjoin(TaskTemplate, TaskTemplate.task_id == Task.id)
        .order_by(Task.id)
    )
    if exam:
        query = query.where(Exam.code == exam)
    if topic:
        query = query.where(Topic.code == topic)
    if status:
        query = query.where(Task.review_status == status)
    if has_figure is not None:
        query = query.where(Task.has_figure == has_figure)
    if without_scoring:
        query = query.where(Task.answer_format == "otwarte", Task.scoring.is_(None))
    if template == "brak":
        query = query.where(TaskTemplate.task_id.is_(None))
    elif template:
        query = query.where(TaskTemplate.review_status == template)
    if sheet:
        # Zadania arkusza w kolejności z arkusza, a nie w kolejności dodania do bazy.
        query = query.where(*sheet_conditions(sheet)).order_by(None)
        query = query.order_by(Task.number, Task.subnumber)
    if commented is not None:
        query = query.where(open_comments > 0 if commented else open_comments == 0)

    return [
        {
            "id": task.id,
            "exam": exam_code,
            "topic": topic_name,
            "source": source_name,
            "year": task.year,
            "formula": task.formula,
            "number": task.number,
            "subnumber": task.subnumber,
            "content": task.content,
            "review_status": task.review_status,
            "template_status": template_status,
            "open_comments": comments,
        }
        for task, exam_code, topic_name, source_name, template_status, comments in session.execute(
            query
        )
    ]


FIGURES = TypeAdapter(dict[str, Figure])


# Podgląd rysunków przy każdej zmianie pola w panelu. Przeglądarka nie policzy wykresu ze wzoru,
# więc rysunki idą przez backend, który dopisuje punkty i zwraca te same błędy co przy zapisie.
@router.post("/figures")
def preview_figures(figures: dict):
    try:
        parsed = FIGURES.validate_python(figures)
    except ValidationError as error:
        problems = [describe(problem, "rysunki") for problem in error.errors()]
        return {"figures": None, "problems": problems}
    problems = [
        f"rysunek {place}: {problem}"
        for place, figure in parsed.items()
        for problem in figure_problems(figure)
    ]
    return {"figures": figures_with_points(figures_json(parsed)), "problems": problems}


@router.get("/tasks/{task_id}")
def get_task(task_id: int, session: Session = Depends(get_session)):
    return task_details(session, load_task(session, task_id))


@router.put("/tasks/{task_id}")
def update_task(task_id: int, update: TaskUpdate, session: Session = Depends(get_session)):
    task = load_task(session, task_id)

    problems = task_problems(update)
    topic = session.scalar(
        select(Topic).where(Topic.exam_id == task.exam_id, Topic.code == update.topic)
    )
    if topic is None:
        problems.append(f"nieznany temat {update.topic}")
    kind = session.scalar(
        select(SourceKind).where(
            SourceKind.exam_id == task.exam_id, SourceKind.code == update.source
        )
    )
    if kind is None:
        problems.append(f"nieznane źródło {update.source}")
    if update.review_status == "sprawdzone" and update.answer is None:
        problems.append("sprawdzone zadanie musi mieć odpowiedź")
    if problems:
        raise rejected(problems)

    task.topic_id = topic.id
    task.source_kind_id = kind.id
    task.year = update.year
    task.month = update.month
    task.number = update.number
    task.subnumber = update.subnumber
    task.max_points = update.max_points
    task.content = update.content
    task.has_figure = update.has_figure
    task.answer_format = update.answer_format
    task.choices = update.choices
    task.connector = update.connector
    task.figures = figures_json(update.figures)
    task.answer = update.answer
    task.scoring = scoring_json(update.scoring)
    task.solutions = solutions_json(update.solutions)
    task.specific_difficulties = update.specific_difficulties
    task.dyscalculia = dyscalculia_json(update.dyscalculia)
    if update.review_status == "sprawdzone" and task.review_status != "sprawdzone":
        task.reviewed_at = datetime.now(UTC)
    if update.review_status == "do-sprawdzenia":
        task.reviewed_at = None
    task.review_status = update.review_status

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise rejected(["zadanie z tym źródłem, rokiem, miesiącem i numerem już jest w bazie"])
    return task_details(session, task)


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, session: Session = Depends(get_session)):
    session.delete(load_task(session, task_id))
    session.commit()


def load_tasks(session: Session, ids: list[int]) -> list[Task]:
    tasks = session.scalars(select(Task).where(Task.id.in_(ids))).all()
    if not tasks or len(tasks) != len(set(ids)):
        raise rejected(["części zaznaczonych zadań nie ma w bazie"])
    return tasks


# Zmienia temat wielu zadań naraz: wszystkie albo żadne.
@router.post("/tasks/topic")
def change_topic(body: TopicChange, session: Session = Depends(get_session)):
    tasks = load_tasks(session, body.ids)
    exam_ids = {task.exam_id for task in tasks}
    if len(exam_ids) > 1:
        raise rejected(["zaznaczone zadania są z różnych egzaminów"])
    topic = session.scalar(
        select(Topic).where(Topic.exam_id == exam_ids.pop(), Topic.code == body.topic)
    )
    if topic is None:
        raise rejected([f"nieznany temat {body.topic}"])

    for task in tasks:
        task.topic_id = topic.id
    session.commit()
    return {"changed": len(tasks)}


# Masowo można tylko cofnąć zadania do sprawdzenia; „sprawdzone” zostaje decyzją dla
# każdego zadania osobno.
@router.post("/tasks/reopen")
def reopen_tasks(body: TaskIds, session: Session = Depends(get_session)):
    tasks = load_tasks(session, body.ids)
    for task in tasks:
        task.review_status = "do-sprawdzenia"
        task.reviewed_at = None
    session.commit()
    return {"changed": len(tasks)}


# Następne zadanie do sprawdzenia po podanym id; po ostatnim wraca do początku listy.
@router.get("/next")
def next_task(after: int = 0, session: Session = Depends(get_session)):
    query = select(Task.id).where(Task.review_status == "do-sprawdzenia").order_by(Task.id)
    next_id = session.scalar(query.where(Task.id > after)) or session.scalar(query)
    return {"id": next_id}


def exported_task(session: Session, task: Task) -> dict:
    fields = {
        "source": session.get(SourceKind, task.source_kind_id).code,
        "year": task.year,
        "month": task.month,
        "number": task.number,
        "subnumber": task.subnumber,
        "max_points": task.max_points,
        "content": task.content,
        "has_figure": task.has_figure,
        "answer_format": task.answer_format,
        "choices": task.choices,
        "connector": task.connector,
        "figures": task.figures,
        "answer": task.answer,
        "scoring": task.scoring,
        "solutions": task.solutions,
        "specific_difficulties": task.specific_difficulties,
        "dyscalculia": task.dyscalculia,
    }
    # Puste pola pomijane jak w plikach od Gemini, żeby plik dało się czytać.
    return {key: value for key, value in fields.items() if value is not None}


# Plik w formacie importu, więc zadania sprawdzone lokalnie można wczytać w bazie online.
# Format ma jeden egzamin, temat, formułę i sposób odczytu na cały plik.
@router.post("/export")
def export_tasks(body: TaskIds, session: Session = Depends(get_session)):
    tasks = sorted(load_tasks(session, body.ids), key=lambda task: task.id)
    shared = {(task.topic_id, task.read_method, task.read_model, task.formula) for task in tasks}
    if len(shared) > 1:
        raise rejected(
            ["zaznacz zadania z jednego tematu, z jedną formułą i jednym sposobem odczytu"]
        )
    first = tasks[0]
    return {
        "exam": session.get(Exam, first.exam_id).code,
        "topic": session.get(Topic, first.topic_id).code,
        "read_method": first.read_method,
        "read_model": first.read_model,
        "formula": first.formula,
        "tasks": [exported_task(session, task) for task in tasks],
    }


@router.post("/import")
def import_text(body: ImportText, session: Session = Depends(get_session)):
    try:
        ids = import_tasks(session, parse_json(body.text))
    except ImportRejected as error:
        raise rejected(error.problems) from None
    session.commit()
    return {"ids": ids}


@router.post("/import-scoring")
def import_scoring_text(body: ImportText, session: Session = Depends(get_session)):
    try:
        ids, skipped = import_scoring(session, parse_json(body.text))
    except ImportRejected as error:
        raise rejected(error.problems) from None
    session.commit()
    return {"ids": ids, "skipped": skipped}
