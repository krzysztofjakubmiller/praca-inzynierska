from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.access import require_panel_password
from app.db import get_session
from app.equivalence import Unreadable
from app.figures import figures_with_points
from app.models import Exam, SourceKind, Task, TaskTemplate, TemplateComment, Topic
from app.panel import load_task, rejected, sheet_conditions
from app.variants import Template, check_template, draw_values, render, shuffled

router = APIRouter(prefix="/api/panel", dependencies=[Depends(require_panel_password)])

# Tyle wariantów do obejrzenia obok oryginału przy akceptacji.
PREVIEW_SEEDS = (1, 2, 3)


class TemplateBody(BaseModel):
    body: dict


class CommentIn(BaseModel):
    # Liczby wariantu z podglądu; None przy oryginale.
    variant: dict | None = None
    whole_template: bool = False
    text: str


class CommentDone(BaseModel):
    done: bool


# Temat albo arkusz; puste pole to brak tego warunku.
class TemplateGroup(BaseModel):
    exam: str
    topic: str = ""
    sheet: str = ""


def preview(body: dict, answer_format: str = "") -> list[dict]:
    # Oryginał i kilka wariantów tak, jak zobaczy je uczeń, razem z tasowaniem A–D.
    try:
        template = Template.model_validate(body)
        shown = [{"variant": None, **render(template, template.original)}]
    except (ValueError, Unreadable):
        return []
    for seed in PREVIEW_SEEDS:
        variant = draw_values(template, seed, answer_format)
        if variant and all(item["variant"] != variant for item in shown):
            shown.append({"variant": variant, **shuffled(render(template, variant), variant)})
    # Uczeń dostaje wykresy ze wzoru z punktami, więc podgląd też.
    return [item | {"figures": figures_with_points(item["figures"])} for item in shown]


def template_comments(session: Session, task_id: int) -> list[dict]:
    rows = session.scalars(
        select(TemplateComment)
        .where(TemplateComment.task_id == task_id)
        .order_by(TemplateComment.created_at, TemplateComment.id)
    )
    return [
        {
            "id": row.id,
            "variant": row.variant,
            "whole_template": row.whole_template,
            "text": row.text,
            "done": row.done,
            "created_at": row.created_at,
        }
        for row in rows
    ]


def template_details(session: Session, row: TaskTemplate) -> dict:
    return {
        "body": row.body,
        "ai_body": row.ai_body,
        "read_method": row.read_method,
        "read_model": row.read_model,
        "review_status": row.review_status,
        "check_result": row.check_result,
        "preview": preview(row.body, session.get(Task, row.task_id).answer_format),
        "comments": template_comments(session, row.task_id),
    }


def load_template(session: Session, task_id: int) -> TaskTemplate:
    row = session.get(TaskTemplate, load_task(session, task_id).id)
    if row is None:
        raise HTTPException(status_code=404, detail=["zadanie nie ma szablonu"])
    return row


@router.get("/tasks/{task_id}/template")
def get_template(task_id: int, session: Session = Depends(get_session)):
    row = session.get(TaskTemplate, load_task(session, task_id).id)
    return template_details(session, row) if row else None


# Poprawka w panelu: szablon wraca do sprawdzenia, a kopia od AI zostaje do pomiaru.
@router.put("/tasks/{task_id}/template")
def save_template(task_id: int, data: TemplateBody, session: Session = Depends(get_session)):
    task = load_task(session, task_id)
    row = session.get(TaskTemplate, task.id)
    if row is None:
        row = TaskTemplate(task_id=task.id, read_method="recznie")
        session.add(row)
    row.body = data.body
    row.check_result = check_template(task, data.body)
    row.review_status = "do-sprawdzenia"
    row.reviewed_at = None
    session.commit()
    return template_details(session, row)


# Sprawdzenie od nowa, bo zadanie mogło się zmienić od ostatniego sprawdzenia szablonu.
@router.post("/tasks/{task_id}/template/accept")
def accept_template(task_id: int, session: Session = Depends(get_session)):
    row = load_template(session, task_id)
    row.check_result = check_template(load_task(session, task_id), row.body)
    if not row.check_result["passed"]:
        session.commit()
        raise HTTPException(status_code=422, detail=row.check_result["problems"])
    accept(session, row)
    session.commit()
    return template_details(session, row)


# Akceptacja to decyzja, że uwagi do szablonu są załatwione, więc nieodhaczone komentarze
# przestają się liczyć na liście zadań.
def accept(session: Session, row: TaskTemplate):
    row.review_status = "sprawdzone"
    row.reviewed_at = datetime.now(UTC)
    session.execute(
        update(TemplateComment)
        .where(TemplateComment.task_id == row.task_id, TemplateComment.done.is_(False))
        .values(done=True)
    )


# Zadanie zostaje w oryginale w powtórkach i w arkuszu sprawdzającym, a szablon zostaje w bazie,
# gdyby decyzja się zmieniła.
@router.post("/tasks/{task_id}/template/without-variant")
def template_without_variant(task_id: int, session: Session = Depends(get_session)):
    row = load_template(session, task_id)
    row.review_status = "bez-wariantu"
    row.reviewed_at = datetime.now(UTC)
    session.commit()
    return template_details(session, row)


@router.delete("/tasks/{task_id}/template", status_code=204)
def delete_template(task_id: int, session: Session = Depends(get_session)):
    session.delete(load_template(session, task_id))
    session.commit()


def group_templates(session: Session, choice: TemplateGroup) -> list[tuple[Task, TaskTemplate]]:
    # Bez tematu i arkusza byłyby to wszystkie szablony egzaminu, a każdy jest losowany od nowa.
    if not choice.topic and not choice.sheet:
        raise rejected(["Wybierz temat albo arkusz."])
    query = (
        select(Task, TaskTemplate)
        .join(TaskTemplate, TaskTemplate.task_id == Task.id)
        .join(Topic, Topic.id == Task.topic_id)
        .join(Exam, Exam.id == Task.exam_id)
        .join(SourceKind, SourceKind.id == Task.source_kind_id)
        .where(Exam.code == choice.exam)
        .order_by(Task.year.desc(), Task.month.desc(), Task.number, Task.subnumber)
    )
    if choice.topic:
        query = query.where(Topic.code == choice.topic)
    if choice.sheet:
        query = query.where(*sheet_conditions(choice.sheet))
    return session.execute(query).all()


# Wszystkie szablony tematu albo arkusza na jednej stronie, żeby przejrzeć je naraz
# przed akceptacją.
@router.get("/templates/preview")
def group_preview(
    exam: str, topic: str = "", sheet: str = "", session: Session = Depends(get_session)
):
    group = TemplateGroup(exam=exam, topic=topic, sheet=sheet)
    return [
        {
            "task_id": task.id,
            "source": session.get(SourceKind, task.source_kind_id).name,
            "year": task.year,
            "formula": task.formula,
            "number": task.number,
            "subnumber": task.subnumber,
            "review_status": row.review_status,
            "check_result": row.check_result,
            "preview": preview(row.body, task.answer_format),
            "comments": template_comments(session, task.id),
        }
        for task, row in group_templates(session, group)
    ]


# Akceptacja całego tematu albo arkusza. Każdy szablon sprawdzany od nowa, bo zadanie mogło
# się zmienić; te, które nie przeszły, zostają do poprawki na stronie zadania.
@router.post("/templates/accept")
def accept_group(choice: TemplateGroup, session: Session = Depends(get_session)):
    accepted, failed = [], []
    for task, row in group_templates(session, choice):
        if row.review_status != "do-sprawdzenia":
            continue
        row.check_result = check_template(task, row.body)
        if row.check_result["passed"]:
            accept(session, row)
            accepted.append(task.id)
        else:
            failed.append(task.id)
    session.commit()
    return {"accepted": accepted, "failed": failed}


@router.post("/tasks/{task_id}/template/comments")
def add_comment(task_id: int, data: CommentIn, session: Session = Depends(get_session)):
    row = load_template(session, task_id)
    text = data.text.strip()
    if not text:
        raise rejected(["Komentarz jest pusty."])
    session.add(
        TemplateComment(
            task_id=row.task_id,
            variant=None if data.whole_template else data.variant,
            whole_template=data.whole_template,
            text=text,
        )
    )
    session.commit()
    return template_comments(session, row.task_id)


@router.patch("/template-comments/{comment_id}")
def mark_comment(comment_id: int, data: CommentDone, session: Session = Depends(get_session)):
    row = session.get(TemplateComment, comment_id)
    if row is None:
        raise HTTPException(status_code=404, detail=["nie ma takiego komentarza"])
    row.done = data.done
    session.commit()
    return template_comments(session, row.task_id)
