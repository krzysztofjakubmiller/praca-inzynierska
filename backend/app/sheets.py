import json
import random
import re
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.access import require_admin
from app.accounts import current_account
from app.db import get_session
from app.figures import figures_with_points
from app.grading import clean_explanation
from app.models import (
    Account,
    AiRequest,
    Exam,
    SheetAttempt,
    SheetComposition,
    SheetVariant,
    Solution,
    SourceKind,
    Task,
    TaskTemplate,
    Topic,
)
from app.practice import (
    CLOSED_FORMATS,
    READY_FOR_STUDENT,
    ChatMessage,
    ai_answer,
    answer_key,
    can_reread,
    chat_text,
    check_ai_budget,
    decoded_image,
    grade_by_ai,
    grading_question,
    save_ai_request,
    scored_points,
    sent_as,
    task_for_student,
)
from app.profile import studied_topics
from app.reviews import sync_sheet_card, task_points
from app.sheet_catalog import FULL_POINTS, ExamCode, sheet_key, sheet_minutes
from app.sheet_compositions import (
    can_open, edition_info, edition_keys, edition_view, load_edition, open_edition, stored_task,
)
from app.variants import checked_template, is_variant, pick_variant, task_with_variant

router = APIRouter(prefix="/api/sheets")
panel_router = APIRouter(
    prefix="/api/panel/sheets", dependencies=[Depends(require_admin)]
)

# Średni czas innych uczniów dopiero od tylu osób; z jednej czy dwóch nic nie wynika.
MIN_STUDENTS = 3
VARIANT_PREFIX = "wariant-"


class SheetAnswer(BaseModel):
    task_id: int
    # Zadanie zamknięte: zaznaczona odpowiedź.
    answer: str | None = None
    # Zadanie otwarte: wpisane wyniki końcowe, puste pole to brak wyniku.
    answers: list[str] | None = None
    # Czas przy zadaniu, ze wszystkimi powrotami do niego.
    seconds: int = Field(ge=0)


class SheetIn(BaseModel):
    # Podejście założone przy pierwszym zapisie odpowiedzi; puste, gdy nic jeszcze nie zapisano.
    attempt_id: int | None = None
    started_at: datetime
    paused_seconds: int = Field(ge=0)
    answers: list[SheetAnswer]


class CheckIn(BaseModel):
    attempt_id: int | None = None
    started_at: datetime
    answer: SheetAnswer
    # Zadanie otwarte: zdjęcie rozwiązania w base64 albo opis na czacie zamiast wpisanego wyniku.
    image: str | None = None
    image_type: Literal["image/jpeg", "image/png"] | None = None
    messages: list[ChatMessage] | None = Field(default=None, min_length=1, max_length=20)


# Puste punkty usuwają tę ocenę; zostają pozostałe.
class ManualPoints(BaseModel):
    points: int | None = Field(default=None, ge=0)


class VariantName(BaseModel):
    name: str = Field(max_length=60)


def final_points(session: Session, attempts: list[SheetAttempt]) -> dict[int, int]:
    solved = session.execute(
        select(Solution.sheet_attempt_id, Solution.task_id, Solution.points).where(
            Solution.sheet_attempt_id.in_([attempt.id for attempt in attempts])
        )
    ).all()
    totals = {}
    for attempt in attempts:
        points = {task_id: value for owner, task_id, value in solved if owner == attempt.id}
        manual = {int(task_id): grades for task_id, grades in attempt.manual_points.items()}
        totals[attempt.id] = sum(
            task_points(points.get(task_id, 0), manual.get(task_id, {}))
            for task_id in points.keys() | manual.keys()
        )
    return totals


# Ocena ucznia albo admina przy zadaniu otwartym; zamknięte zawsze liczy program.
def save_manual_points(
    session: Session, attempt: SheetAttempt, task_id: int, who: str, points: int | None
):
    solved = session.scalar(
        select(Solution).where(
            Solution.sheet_attempt_id == attempt.id, Solution.task_id == task_id
        )
    )
    if solved is None and str(task_id) not in attempt.skipped_seconds:
        raise HTTPException(status_code=404, detail=["Tego zadania nie ma w arkuszu."])
    if attempt.composition_key:
        exam = session.get(Exam, attempt.exam_id).code
        saved = session.get(SheetVariant, attempt.sheet_variant_id or 0)
        _, _, items = load_edition(session, exam, attempt.composition_key, saved)
        task = stored_task(next(item for item in items if item["task"]["id"] == task_id))
    else:
        task = session.get(Task, task_id)
    if task.answer_format != "otwarte":
        raise HTTPException(
            status_code=422, detail=["Punkty wpisuje się tylko przy zadaniach otwartych."]
        )
    if points is not None and points > task.max_points:
        raise HTTPException(
            status_code=422,
            detail=[f"Za to zadanie można dostać od 0 do {task.max_points} pkt."],
        )
    grades = {
        key: value
        for key, value in attempt.manual_points.get(str(task_id), {}).items()
        if key != who
    }
    if points is not None:
        grades[who] = points
    # Nowy słownik zamiast zmiany w miejscu, bo SQLAlchemy nie widzi zmian wewnątrz JSONB.
    manual = {key: value for key, value in attempt.manual_points.items() if key != str(task_id)}
    if grades:
        manual[str(task_id)] = grades
    attempt.manual_points = manual
    sync_sheet_card(session, attempt, task, solved)
    session.commit()


def enough_points(exam: str, points: int) -> bool:
    return points * 2 >= FULL_POINTS[exam]


def sheet_tasks(session: Session, exam: str, key: str) -> tuple[SourceKind, list[Task]]:
    missing = HTTPException(status_code=404, detail=["Nie ma takiego arkusza."])
    parts = key.split("-")
    if len(parts) != 4 or not all(part.isdigit() for part in parts[1:]):
        raise missing
    year, month, formula = (int(part) for part in parts[1:])
    rows = session.execute(
        select(Task, READY_FOR_STUDENT)
        .join(SourceKind, SourceKind.id == Task.source_kind_id)
        .join(Exam, Exam.id == Task.exam_id)
        .where(
            Exam.code == exam,
            SourceKind.code == parts[0],
            Task.year == year,
            Task.month == month,
            Task.formula == formula,
        )
        .order_by(Task.number, Task.subnumber)
    ).all()
    tasks = [task for task, _ in rows]
    enough = enough_points(exam, sum(task.max_points for task in tasks))
    if not enough or not all(ready for _, ready in rows):
        raise missing
    return session.get(SourceKind, tasks[0].source_kind_id), tasks


# Wariant arkusza spod klucza „wariant-<id>”; None, gdy to klucz innego arkusza. Bez konta szuka
# właściciel w panelu, uczeń widzi tylko swoje.
def sheet_variant(
    session: Session, exam: str, key: str, account: Account | None = None
) -> SheetVariant | None:
    if not key.startswith(VARIANT_PREFIX):
        return None
    number = key.removeprefix(VARIANT_PREFIX)
    saved = session.get(SheetVariant, int(number)) if re.fullmatch(r"[0-9]{1,9}", number) else None
    if (
        saved is None
        or saved.deleted_at
        or saved.exam != exam
        or (account and saved.account_id != account.id)
    ):
        raise HTTPException(status_code=404, detail=["Nie ma takiego arkusza."])
    return saved


# Numer liczony z kolejności, więc po usunięciu wariantu następne same przesuwają się o jeden.
# Usunięty ma 0, żeby oddane podejście nie wyglądało na oryginał.
def variant_number(session: Session, saved: SheetVariant | None) -> int | None:
    if saved is None:
        return None
    if saved.deleted_at:
        return 0
    return session.scalar(
        select(func.count()).where(
            SheetVariant.account_id == saved.account_id,
            SheetVariant.exam == saved.exam,
            SheetVariant.sheet_key == saved.sheet_key,
            SheetVariant.deleted_at.is_(None),
            SheetVariant.id <= saved.id,
        )
    )


# Zestaw, z którego jest arkusz albo jego wariant; None przy arkuszu CKE.
def composition_of(key: str, saved: SheetVariant | None) -> str | None:
    base = saved.sheet_key if saved else key
    return base if base.startswith("zestaw-") else None


# Zadania arkusza i liczby wariantów po id zadania (puste przy arkuszu CKE).
def sheet_for_student(
    session: Session, exam: str, key: str, account: Account | None = None
) -> tuple[SourceKind, list[Task], dict[int, dict]]:
    saved = sheet_variant(session, exam, key, account)
    if saved:
        source, tasks = sheet_tasks(session, exam, saved.sheet_key)
        return source, tasks, saved_params(session, tasks, saved)
    source, tasks = sheet_tasks(session, exam, key)
    return source, tasks, {}


# Szablon poprawiony po zapisaniu wariantu może nie znać już tych liczb; zadanie wraca wtedy
# do oryginału, a reszta arkusza działa dalej.
def saved_params(session: Session, tasks: list[Task], saved: SheetVariant) -> dict[int, dict]:
    variants = {}
    for task in tasks:
        params = saved.params.get(str(task.id))
        template = checked_template(session, task) if params else None
        if template and is_variant(template, params):
            variants[task.id] = params
    return variants


def shown_tasks(session: Session, tasks: list[Task], variants: dict[int, dict]) -> list[Task]:
    return [
        task_with_variant(session, task, variants[task.id]) if task.id in variants else task
        for task in tasks
    ]


# Przed trasami z egzaminem w adresie, bo „attempts” pasowałoby też do /{exam}/{key}.
@router.get("/attempts/{attempt_id}")
def sheet_result(
    attempt_id: int,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    return attempt_result(session, own_attempt(session, attempt_id, account))


def own_attempt(session: Session, attempt_id: int, account: Account) -> SheetAttempt:
    attempt = session.get(SheetAttempt, attempt_id)
    if attempt is None or attempt.account_id != account.id or attempt.finished_at is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego arkusza."])
    return attempt


@router.put("/attempts/{attempt_id}/tasks/{task_id}/points")
def set_manual_points(
    attempt_id: int,
    task_id: int,
    body: ManualPoints,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    attempt = own_attempt(session, attempt_id, account)
    save_manual_points(session, attempt, task_id, "uczen", body.points)
    return attempt_result(session, attempt)


# Warianty, które uczeń ma na liście, od najstarszego.
def saved_variants(session: Session, exam: str, account: Account) -> list[SheetVariant]:
    return session.scalars(
        select(SheetVariant)
        .where(
            SheetVariant.account_id == account.id,
            SheetVariant.exam == exam,
            SheetVariant.deleted_at.is_(None),
        )
        .order_by(SheetVariant.id)
    ).all()


# Arkusz na liście, a za nim jego warianty. last: ostatnie podejścia pod id wariantu.
def with_variants(sheet: dict, saved: list[SheetVariant], last: dict) -> list[dict]:
    variants = [variant for variant in saved if variant.sheet_key == sheet["key"]]
    return [
        {**sheet, "variant_number": None, "variant_name": None, "variant_of": None},
        *(
            {
                **sheet,
                "key": f"{VARIANT_PREFIX}{variant.id}",
                "variant_number": number,
                "variant_name": variant.name,
                "variant_of": sheet["key"],
                "variant_tasks": len(variant.params),
                "last": last.get(variant.id),
            }
            for number, variant in enumerate(variants, start=1)
        ),
    ]


# Arkusze egzaminu, od najnowszego, z ostatnim wynikiem ucznia.
@router.get("/{exam}")
def list_sheets(
    exam: ExamCode,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    rows = session.execute(
        select(
            SourceKind.id,
            SourceKind.code,
            SourceKind.name,
            Task.year,
            Task.month,
            Task.formula,
            func.count(),
            func.sum(Task.max_points),
            func.bool_and(READY_FOR_STUDENT),
            func.count(TaskTemplate.task_id),
        )
        .join(SourceKind, SourceKind.id == Task.source_kind_id)
        .join(Exam, Exam.id == Task.exam_id)
        .outerjoin(
            TaskTemplate,
            and_(TaskTemplate.task_id == Task.id, TaskTemplate.review_status == "sprawdzone"),
        )
        .where(Exam.code == exam)
        .group_by(SourceKind.id, Task.year, Task.month, Task.formula)
        .order_by(Task.year.desc(), Task.month.desc(), Task.formula.desc())
    ).all()
    attempts = session.scalars(
        select(SheetAttempt)
        .where(
            SheetAttempt.account_id == account.id,
            SheetAttempt.finished_at.is_not(None),
            SheetAttempt.composition_key.is_(None),
        )
        .order_by(SheetAttempt.finished_at)
    ).all()
    totals = final_points(session, attempts)
    # Późniejsze podejście nadpisuje wcześniejsze, więc zostaje ostatnie. Wariant ma własne.
    last = {
        attempt.sheet_variant_id
        or (attempt.source_kind_id, attempt.year, attempt.month, attempt.formula): {
            "id": attempt.id,
            "points": totals[attempt.id],
        }
        for attempt in attempts
    }
    saved = saved_variants(session, exam, account)
    sheets = []
    for source_id, code, name, year, month, formula, count, points, ready, changing in rows:
        if not ready or not enough_points(exam, points):
            continue
        key = sheet_key(code, year, month, formula)
        sheet = {
            "key": key,
            "source": name,
            "year": year,
            "month": month,
            "formula": formula,
            "tasks": count,
            "points": points,
            "full_points": FULL_POINTS[exam],
            "variant_tasks": changing,
            "last": last.get((source_id, year, month, formula)),
        }
        sheets.extend(with_variants(sheet, saved, last))
    return sheets


# Nowy wariant arkusza: te same zadania w tej samej kolejności, z losowymi liczbami tam,
# gdzie zadanie ma sprawdzony szablon.
@router.post("/{exam}/{key}/warianty")
def add_variant(
    exam: ExamCode,
    key: str,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    if composition_of(key, None):
        _, _, items = open_edition(session, exam, key, account)
        ids = [item["task"]["id"] for item in items]
        tasks = session.scalars(select(Task).where(Task.id.in_(ids))).all()
    else:
        _, tasks = sheet_tasks(session, exam, key)
    # Jedno ziarno na cały arkusz, żeby zadania ze wspólnym wstępem dostały te same liczby.
    seed = random.randrange(2**31)
    picked = {str(task.id): pick_variant(session, task, seed) for task in tasks}
    params = {task_id: values for task_id, values in picked.items() if values is not None}
    if not params:
        raise HTTPException(
            status_code=409, detail=["Żadne zadanie z tego arkusza nie ma jeszcze wariantu."]
        )
    saved = SheetVariant(account_id=account.id, exam=exam, sheet_key=key, params=params)
    session.add(saved)
    session.commit()
    return {"key": f"{VARIANT_PREFIX}{saved.id}"}


# Pusta nazwa przywraca domyślną.
@router.put("/{exam}/{key}/nazwa", status_code=204)
def rename_variant(
    exam: ExamCode,
    key: str,
    body: VariantName,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    saved = sheet_variant(session, exam, key, account)
    if saved is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego wariantu."])
    saved.name = body.name.strip() or None
    session.commit()


@router.delete("/{exam}/{key}", status_code=204)
def remove_variant(
    exam: ExamCode,
    key: str,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    saved = sheet_variant(session, exam, key, account)
    if saved is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego wariantu."])
    saved.deleted_at = datetime.now(UTC)
    session.commit()


# Arkusze ułożone w panelu albo przez korepetytora. Przed /{exam}/{key}, bo „sprawdzajace”
# pasowałoby też tam.
@router.get("/{exam}/sprawdzajace")
def list_check_sheets(
    exam: ExamCode,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    attempts = session.scalars(
        select(SheetAttempt)
        .join(Exam, Exam.id == SheetAttempt.exam_id)
        .where(
            SheetAttempt.account_id == account.id,
            SheetAttempt.finished_at.is_not(None),
            Exam.code == exam,
            SheetAttempt.composition_key.is_not(None),
        )
        .order_by(SheetAttempt.finished_at)
    ).all()
    totals = final_points(session, attempts)
    last = {
        attempt.sheet_variant_id or attempt.composition_key: {
            "id": attempt.id,
            "points": totals[attempt.id],
        }
        for attempt in attempts
    }
    saved = saved_variants(session, exam, account)
    changing = set(
        session.scalars(
            select(TaskTemplate.task_id).where(TaskTemplate.review_status == "sprawdzone")
        )
    )
    sheets = []
    entries = session.scalars(
        select(SheetComposition)
        .where(SheetComposition.exam == exam, SheetComposition.approved_at.is_not(None))
        .order_by(SheetComposition.id.desc())
    )
    for entry in entries:
        if not can_open(entry, account):
            continue
        for edition in entry.editions:
            view = edition_view(entry, edition, entry.editions[edition], set())
            view["variant_tasks"] = sum(task["id"] in changing for task in view["tasks"])
            view["tasks"] = len(view["tasks"])
            view["last"] = last.get(view["key"])
            sheets.extend(with_variants(view, saved, last))
    return sheets


# Historia ucznia: wszystkie oddane podejścia do arkuszy egzaminu, od najnowszego, także do
# usuniętych wariantów. Przed /{exam}/{key}, jak „sprawdzajace”.
@router.get("/{exam}/rozwiazane")
def list_solved_sheets(
    exam: ExamCode,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    attempts = session.scalars(
        select(SheetAttempt)
        .join(Exam, Exam.id == SheetAttempt.exam_id)
        .where(
            SheetAttempt.account_id == account.id,
            SheetAttempt.finished_at.is_not(None),
            Exam.code == exam,
        )
        .order_by(SheetAttempt.finished_at.desc())
    ).all()
    totals = final_points(session, attempts)
    rows = []
    for attempt in attempts:
        saved = session.get(SheetVariant, attempt.sheet_variant_id or 0)
        rows.append(
            {
                **finished_sheet(session, attempt, totals[attempt.id]),
                "variant_name": saved.name if saved else None,
            }
        )
    return rows


@router.get("/{exam}/{key}")
def get_sheet(
    exam: ExamCode,
    key: str,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    studied = set(studied_topics(session, account.id, exam))
    saved = sheet_variant(session, exam, key, account)
    if composition := composition_of(key, saved):
        entry, edition, items = open_edition(session, exam, composition, account, saved)
        return edition_view(entry, edition, items, studied) | {
            "key": key,
            "variant_number": variant_number(session, saved),
            "variant_name": saved.name if saved else None,
        }
    source, tasks, variants = sheet_for_student(session, exam, key, account)
    points = sum(task.max_points for task in tasks)
    numbers = {task.number for task in tasks}
    return {
        "key": key,
        "source": source.name,
        "year": tasks[0].year,
        "month": tasks[0].month,
        "formula": tasks[0].formula,
        "minutes": sheet_minutes(exam, points),
        "points": points,
        "full_points": FULL_POINTS[exam],
        # Numery wyciętych zadań. Za ostatnim zadaniem w bazie braków nie widać.
        "missing": [number for number in range(1, max(numbers)) if number not in numbers],
        "variant_number": variant_number(session, saved),
        "variant_name": saved.name if saved else None,
        "tasks": [
            {
                **task_for_student(session, task, variants.get(task.id)),
                "studied": session.get(Topic, task.topic_id).code in studied,
            }
            for task in tasks
        ],
    }


def answered(task: Task, given: SheetAnswer | None) -> bool:
    if given is None:
        return False
    if task.answer_format in CLOSED_FORMATS:
        return bool((given.answer or "").strip())
    if task.scoring["results"]:
        return any(answer.strip() for answer in given.answers or [])
    # Dowód pisze się na kartce, więc liczy się samo wejście w zadanie, jak na liście numerów.
    return given.seconds > 0


def sheet_points(task: Task, given: SheetAnswer) -> int:
    if task.answer_format in CLOSED_FORMATS:
        return scored_points(task, given.answer, None)
    return scored_points(task, None, given.answers or [""] * len(task.scoring["results"]))


# Zadania arkusza z liczbami, które widzi uczeń, liczby wariantów i pola podejścia, po których
# poznaje się, do którego arkusza ono należy.
def sheet_to_solve(
    session: Session, exam: str, key: str, account: Account
) -> tuple[list[Task], dict, dict]:
    saved = sheet_variant(session, exam, key, account)
    composition_key = composition_of(key, saved)
    if composition_key:
        tasks, variants = composition_tasks(session, exam, composition_key, account, saved)
    else:
        _, tasks, variants = sheet_for_student(session, exam, key, account)
        tasks = shown_tasks(session, tasks, variants)
    source = session.get(SourceKind, tasks[0].source_kind_id)
    return tasks, variants, {
        "exam_id": source.exam_id,
        "source_kind_id": source.id,
        "year": tasks[0].year,
        "month": tasks[0].month,
        "formula": tasks[0].formula,
        "composition_key": composition_key,
        "sheet_variant_id": saved.id if saved else None,
    }


# Bez numeru podejście poznaje się po chwili startu, bo odpowiedź serwera z numerem mogła nie
# dojść do ucznia.
def started_attempt(
    session: Session, account: Account, sheet: dict, body: SheetIn | CheckIn
) -> SheetAttempt | None:
    if body.attempt_id is None:
        return session.scalar(
            select(SheetAttempt)
            .filter_by(account_id=account.id, started_at=body.started_at, **sheet)
            .limit(1)
        )
    attempt = session.get(SheetAttempt, body.attempt_id)
    if (
        attempt is None
        or attempt.account_id != account.id
        or any(getattr(attempt, field) != value for field, value in sheet.items())
    ):
        raise HTTPException(status_code=404, detail=["Nie ma takiego arkusza."])
    return attempt


def open_attempt(
    session: Session, account: Account, exam: str, tasks: list[Task], sheet: dict,
    body: SheetIn | CheckIn,
) -> SheetAttempt:
    # Bez blokady konta dwa zapytania naraz założyłyby dwa podejścia do tego samego arkusza.
    session.get(Account, account.id, with_for_update=True)
    attempt = started_attempt(session, account, sheet, body)
    if attempt is None:
        attempt = SheetAttempt(
            account_id=account.id,
            minutes=sheet_minutes(exam, sum(task.max_points for task in tasks)),
            started_at=body.started_at,
            paused_seconds=0,
            **sheet,
        )
        session.add(attempt)
        session.flush()
    return attempt


def new_solution(
    attempt: SheetAttempt, task: Task, given: SheetAnswer, variant: dict | None
) -> Solution:
    is_open = task.answer_format == "otwarte"
    return Solution(
        account_id=attempt.account_id,
        task_id=task.id,
        mode="arkusz",
        answer=None if is_open else given.answer,
        points=sheet_points(task, given),
        open_answer=(
            {
                "answers": given.answers or [],
                "checked": "program" if task.scoring["results"] else "bez-oceny",
            }
            if is_open
            else None
        ),
        sheet_attempt_id=attempt.id,
        seconds=given.seconds,
        variant=variant,
    )


def composition_tasks(
    session: Session, exam: str, key: str, account: Account, saved: SheetVariant | None
) -> tuple[list[Task], dict]:
    _, _, items = open_edition(session, exam, key, account, saved)
    tasks = [stored_task(item) for item in items]
    current_ids = set(session.scalars(select(Task.id).where(Task.id.in_([t.id for t in tasks]))))
    if current_ids != {task.id for task in tasks}:
        raise HTTPException(409, detail=["Usunięto zadanie z tego zestawu."])
    return tasks, {item["task"]["id"]: item["task"]["variant"] for item in items}


# Sprawdzenie jednego zadania przed oddaniem arkusza. Rozwiązanie zapisuje się od razu, więc
# odpowiedzi nie da się zmienić: drugie sprawdzenie oddaje wynik pierwszego. Wpisany wynik zadania
# otwartego może potem ocenić konduktor, a zdjęcie ocenia od razu.
@router.post("/{exam}/{key}/sprawdz")
def check_task(
    exam: ExamCode,
    key: str,
    body: CheckIn,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    tasks, variants, sheet = sheet_to_solve(session, exam, key, account)
    task = next((task for task in tasks if task.id == body.answer.task_id), None)
    if task is None:
        raise HTTPException(status_code=422, detail=["Zadanie spoza arkusza."])
    solution = None
    attempt = started_attempt(session, account, sheet, body)
    if attempt:
        solution = session.scalar(
            select(Solution).where(
                Solution.sheet_attempt_id == attempt.id, Solution.task_id == task.id
            )
        )
        if solution is None and attempt.finished_at:
            raise HTTPException(status_code=409, detail=["Ten arkusz jest już oddany."])
    if solution is None:
        # Ocena przed zapisem: nieczytelne zdjęcie i pytanie Konduktora nie zabierają próby i nie
        # zaczynają podejścia.
        image = decoded_image(body.image)
        graded = None
        if image or body.messages:
            if task.answer_format != "otwarte":
                raise HTTPException(status_code=422, detail=["AI ocenia tylko zadania otwarte."])
            check_ai_budget(session, account)
            changed = variants.get(task.id) and not sheet["composition_key"]
            original = session.get(Task, task.id) if changed else None
            graded = grade_by_ai(
                session, account, task, original, image, body.image_type, body.messages
            )
            if graded.question:
                return grading_question(session, account, task, graded, body.messages)
        attempt = open_attempt(session, account, exam, tasks, sheet, body)
        solution = new_solution(attempt, task, body.answer, variants.get(task.id))
        session.add(solution)
        if graded:
            solution.points = graded.points
            sent = {"photo": True} if image else {"chat": True}
            solution.open_answer = {"answers": []} | sent | ai_answer(graded)
            session.flush()
            save_ai_request(
                session, account, task, "ocena", graded.reply, image, body.image_type,
                chat_text(body.messages), solution,
            )
    session.commit()
    return {"attempt_id": attempt.id, **checked_view(session, solution, task)}


# Wynik sprawdzonego zadania; po ocenie konduktora także jego wyjaśnienie.
def checked_view(session: Session, solution: Solution, task: Task) -> dict:
    return {
        "id": solution.id,
        "points": solution.points,
        "max_points": task.max_points,
        "answer": answer_key(task),
        "can_reread": can_reread(session, solution),
        **sent_as(solution),
        **best_grade(session, solution),
    }


def given_answers(tasks: list[Task], body: SheetIn) -> dict[int, SheetAnswer]:
    given = {answer.task_id: answer for answer in body.answers}
    if not given.keys() <= {task.id for task in tasks}:
        raise HTTPException(status_code=422, detail=["Zadanie spoza arkusza."])
    return given


# Dowód jest na kartce ucznia, więc przed oddaniem nic o nim nie wiadomo.
def draft_points(task: Task, given: SheetAnswer) -> int | None:
    is_proof = task.answer_format == "otwarte" and not task.scoring["results"]
    return None if is_proof or not answered(task, given) else sheet_points(task, given)


# Zapis odpowiedzi w trakcie arkusza, bez zdradzania wyniku. Dzięki niemu korepetytor widzi
# zadania zrobione, choć niesprawdzone, a uczeń może dokończyć arkusz na innym urządzeniu.
@router.put("/{exam}/{key}/odpowiedzi")
def save_answers(
    exam: ExamCode,
    key: str,
    body: SheetIn,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    tasks, _, sheet = sheet_to_solve(session, exam, key, account)
    given = given_answers(tasks, body)
    attempt = open_attempt(session, account, exam, tasks, sheet, body)
    if attempt.finished_at:
        raise HTTPException(status_code=409, detail=["Ten arkusz jest już oddany."])
    before = {row["task_id"]: row for row in (attempt.draft or {}).get("answers", [])}
    rows = []
    for task in tasks:
        if task.id not in given:
            continue
        row = given[task.id].model_dump()
        old = before.get(task.id)
        # Porównanie wpisanego wzoru z kluczem trwa, więc liczy się go tylko po zmianie odpowiedzi.
        same = old and (old["answer"], old["answers"]) == (row["answer"], row["answers"])
        row["points"] = old["points"] if same else draft_points(task, given[task.id])
        rows.append(row)
    attempt.draft = {"saved_at": datetime.now(UTC).isoformat(), "answers": rows}
    session.commit()
    return {"attempt_id": attempt.id}


def checked_solutions(session: Session, attempt: SheetAttempt) -> list[Solution]:
    return list(session.scalars(
        select(Solution).where(Solution.sheet_attempt_id == attempt.id).order_by(Solution.id)
    ))


def unchecked_answers(attempt: SheetAttempt, checked: list[Solution]) -> list[dict]:
    ids = {solution.task_id for solution in checked}
    return [row for row in (attempt.draft or {}).get("answers", []) if row["task_id"] not in ids]


# Zadania zrobione w nieoddanym arkuszu. Odpowiedź tylko zaznaczona ma tu taką samą postać jak
# sprawdzona, ale tego rozwiązania nie ma w bazie.
def started_solutions(session: Session, attempt: SheetAttempt) -> list[tuple[Solution, Task]]:
    checked = checked_solutions(session, attempt)
    solutions = checked + [
        Solution(
            task_id=row["task_id"],
            mode="arkusz",
            answer=row["answer"],
            open_answer={"answers": row["answers"]} if row["answers"] else None,
            points=row["points"],
            seconds=row["seconds"],
            created_at=datetime.fromisoformat(attempt.draft["saved_at"]),
        )
        for row in unchecked_answers(attempt, checked)
        if row["points"] is not None
    ]
    ids = [solution.task_id for solution in solutions]
    tasks = {task.id: task for task in session.scalars(select(Task).where(Task.id.in_(ids)))}
    # Zadanie mogło zostać usunięte już po zapisie odpowiedzi.
    return [
        (solution, tasks[solution.task_id])
        for solution in solutions
        if solution.task_id in tasks
    ]


# Nieoddane podejście, gdy przeglądarka nie ma swojego zapisu: uczeń zmienił urządzenie albo
# przeglądarka wyczyściła dane.
@router.get("/{exam}/{key}/rozpoczete")
def unfinished_attempt(
    exam: ExamCode,
    key: str,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    tasks, _, sheet = sheet_to_solve(session, exam, key, account)
    attempt = session.scalar(
        select(SheetAttempt)
        .filter_by(account_id=account.id, **sheet)
        .order_by(SheetAttempt.id.desc())
        .limit(1)
    )
    if attempt is None or attempt.finished_at:
        return None
    by_id = {task.id: task for task in tasks}
    solutions = checked_solutions(session, attempt)
    moments = [solution.created_at for solution in solutions]
    if attempt.draft:
        moments.append(datetime.fromisoformat(attempt.draft["saved_at"]))
    return {
        "attempt_id": attempt.id,
        "started_at": attempt.started_at.isoformat(),
        "last_at": max(moments).isoformat(),
        "solutions": [
            {
                "task_id": solution.task_id,
                "answer": solution.answer,
                "answers": (solution.open_answer or {}).get("answers"),
                "seconds": solution.seconds,
                "checked": checked_view(session, solution, by_id[solution.task_id]),
            }
            for solution in solutions
        ]
        + [
            {key: row[key] for key in ("task_id", "answer", "answers", "seconds")}
            | {"checked": None}
            for row in unchecked_answers(attempt, solutions)
        ],
    }


# Wyjaśnienie konduktora z oceny, która dała zapisane punkty.
def best_grade(session: Session, solution: Solution) -> dict:
    if (solution.open_answer or {}).get("checked") != "ai":
        return {}
    requests = session.scalars(
        select(AiRequest)
        .where(AiRequest.solution_id == solution.id, AiRequest.kind == "ocena")
        .order_by(AiRequest.id.desc())
    )
    for request in requests:
        graded = json.loads(request.reply)
        if graded["readable"] and graded["points"] == solution.points:
            return {
                "explanation": clean_explanation(graded["explanation"]),
                "reading": graded["reading"],
                "request_id": request.id,
            }
    return {}


# Oddanie całego arkusza. Zadanie bez odpowiedzi ma w wyniku 0 pkt, ale nie dostaje rozwiązania
# (SheetAttempt.skipped_seconds). Przy zadaniu sprawdzonym wcześniej zmienia się tylko czas.
@router.post("/{exam}/{key}")
def hand_in_sheet(
    exam: ExamCode,
    key: str,
    body: SheetIn,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    tasks, variants, sheet = sheet_to_solve(session, exam, key, account)
    given = given_answers(tasks, body)
    attempt = open_attempt(session, account, exam, tasks, sheet, body)
    # Ponowione oddanie, gdy odpowiedź na pierwsze nie doszła do ucznia.
    if attempt.finished_at:
        return {"id": attempt.id}
    checked = {solution.task_id: solution for solution in checked_solutions(session, attempt)}
    skipped = {}
    attempt.review_cards = {}
    for task in tasks:
        answer = given.get(task.id)
        solution = checked.get(task.id)
        if task.id in checked:
            if answer:
                checked[task.id].seconds = answer.seconds
        elif answered(task, answer):
            solution = new_solution(attempt, task, answer, variants.get(task.id))
            session.add(solution)
        else:
            skipped[str(task.id)] = answer.seconds if answer else 0
        sync_sheet_card(session, attempt, task, solution)
    attempt.skipped_seconds = skipped
    attempt.paused_seconds = body.paused_seconds
    attempt.draft = None
    attempt.finished_at = datetime.now(UTC)
    session.commit()
    return {"id": attempt.id}


# Czas od startu do oddania bez pauz.
def used_seconds(attempt: SheetAttempt) -> int:
    used = (attempt.finished_at - attempt.started_at).total_seconds() - attempt.paused_seconds
    return max(round(used), 0)


# Wynik arkusza z czasami zadań. Ten sam dla ucznia, dla właściciela w panelu i, później,
# dla korepetytora ucznia.
def attempt_result(session: Session, attempt: SheetAttempt) -> dict:
    skipped = {int(task_id): seconds for task_id, seconds in attempt.skipped_seconds.items()}
    manual = {int(task_id): grades for task_id, grades in attempt.manual_points.items()}
    exam = session.get(Exam, attempt.exam_id).code
    info, positions = {}, {}
    saved = session.get(SheetVariant, attempt.sheet_variant_id or 0)
    if attempt.composition_key:
        entry, edition, items = load_edition(session, exam, attempt.composition_key, saved)
        info = edition_info(entry, edition)
        solutions = {
            solution.task_id: solution for solution in session.scalars(
                select(Solution).where(Solution.sheet_attempt_id == attempt.id)
            )
        }
        rows = []
        for item in items:
            view = item["task"]
            positions[view["id"]] = view
            rows.append((
                solutions.get(view["id"]), stored_task(item),
                Topic(code=view["topic"], name=view["topic_name"]),
            ))
    else:
        rows = session.execute(
            select(Solution, Task, Topic)
            .select_from(Task)
            .join(Topic, Topic.id == Task.topic_id)
            .outerjoin(
                Solution,
                and_(Solution.task_id == Task.id, Solution.sheet_attempt_id == attempt.id),
            )
            .where(or_(Solution.id.is_not(None), Task.id.in_(skipped)))
            .order_by(Task.number, Task.subnumber)
        ).all()
    # Klucz z liczb, które uczeń widział. Zadanie bez odpowiedzi nie ma rozwiązania, więc jego
    # liczby bierze się z zapisanego wariantu. Zadania zestawu mają je już wstawione.
    shown, variants = {}, {}
    for solution, task, _ in rows if saved and not positions else []:
        variant = solution.variant if solution else saved.params.get(str(task.id))
        if variant is None:
            continue
        try:
            shown[task.id] = task_with_variant(session, task, variant)
            variants[task.id] = variant
        except ValueError:
            # Szablon poprawiony po oddaniu arkusza nie zna już tych liczb; zostaje klucz oryginału.
            pass
    max_points = sum(task.max_points for _, task, _ in rows)
    studied = set(studied_topics(session, attempt.account_id, exam))
    # Plan: czas egzaminu rozłożony na zadania według punktów.
    seconds_per_point = attempt.minutes * 60 / max_points
    averages = dict(
        session.execute(
            select(Solution.task_id, func.avg(Solution.seconds))
            .join(SheetAttempt, SheetAttempt.id == Solution.sheet_attempt_id)
            .where(
                # Inne liczby to inne zadanie, więc średnia osobno dla każdego arkusza i wariantu.
                SheetAttempt.composition_key.is_not_distinct_from(attempt.composition_key),
                SheetAttempt.sheet_variant_id.is_not_distinct_from(attempt.sheet_variant_id),
                Solution.task_id.in_([task.id for _, task, _ in rows]),
                SheetAttempt.finished_at.is_not(None),
                Solution.account_id != attempt.account_id,
                Solution.seconds > 0,
            )
            .group_by(Solution.task_id)
            .having(func.count(Solution.account_id.distinct()) >= MIN_STUDENTS)
        ).all()
    )
    return {
        "id": attempt.id,
        "exam": exam,
        **info,
        "key": f"{VARIANT_PREFIX}{saved.id}" if saved else attempt.composition_key or sheet_key(
            session.get(SourceKind, attempt.source_kind_id).code,
            attempt.year,
            attempt.month,
            attempt.formula,
        ),
        "source": session.get(SourceKind, attempt.source_kind_id).name,
        "year": attempt.year,
        "month": attempt.month,
        "formula": attempt.formula,
        "minutes": attempt.minutes,
        "variant_number": variant_number(session, saved),
        "variant_name": saved.name if saved else None,
        "finished_at": attempt.finished_at.isoformat(),
        "used_seconds": used_seconds(attempt),
        "points": final_points(session, [attempt])[attempt.id],
        "max_points": max_points,
        "tasks": [
            {
                # Bez rozwiązania, gdy uczeń zostawił zadanie bez odpowiedzi.
                "solution_id": solution.id if solution else None,
                "task_id": task.id,
                "topic": topic.code,
                "topic_name": topic.name,
                "studied": topic.code in studied,
                "number": positions[task.id]["number"] if positions else task.number,
                "subnumber": positions[task.id]["subnumber"] if positions else task.subnumber,
                "answer_format": task.answer_format,
                # Treść jak na arkuszu, w wariancie z jego liczbami.
                "content": shown.get(task.id, task).content,
                "choices": shown.get(task.id, task).choices,
                "connector": task.connector,
                "figures": figures_with_points(shown.get(task.id, task).figures),
                "max_points": task.max_points,
                # Punkty programu albo konduktora; ręczne osobno, żeby dało się je porównać.
                "points": solution.points if solution else 0,
                "tutor_graded": bool(
                    solution
                    and solution.open_answer
                    and solution.open_answer.get("checked") == "ai"
                ),
                "can_reread": bool(solution and can_reread(session, solution)),
                **sent_as(solution),
                "student_points": manual.get(task.id, {}).get("uczen"),
                "admin_points": manual.get(task.id, {}).get("admin"),
                "answer": solution.answer if solution else None,
                "answers": (
                    solution.open_answer["answers"] if solution and solution.open_answer else None
                ),
                "key": answer_key(shown.get(task.id, task)),
                # Liczby wariantu dla Konduktora przy pytaniach o zadanie; puste przy oryginale.
                "variant": positions[task.id]["variant"] if positions else variants.get(task.id),
                "seconds": solution.seconds if solution else skipped[task.id],
                "solved_at": solution.created_at.isoformat() if solution else None,
                "plan_seconds": round(task.max_points * seconds_per_point),
                "average_seconds": (
                    round(averages[task.id]) if task.id in averages else None
                ),
                "rating": solution.rating if solution else None,
                "in_reviews": str(task.id) in (attempt.review_cards or {}),
            }
            for solution, task, topic in rows
        ],
    }


# Wszystkie podejścia wszystkich uczniów, od najnowszego, z tym samym ekranem wyniku co u ucznia.
@panel_router.get("")
def panel_attempts(session: Session = Depends(get_session)):
    rows = session.execute(
        select(SheetAttempt, Account)
        .join(Account, Account.id == SheetAttempt.account_id)
        .where(SheetAttempt.finished_at.is_not(None))
        .order_by(SheetAttempt.finished_at.desc())
    ).all()
    totals = final_points(session, [row[0] for row in rows])
    return [
        {
            **finished_sheet(session, attempt, totals[attempt.id]),
            "student": student.label,
        }
        for attempt, student in rows
    ]


def finished_sheet(session: Session, attempt: SheetAttempt, points: int) -> dict:
    return {
        **sheet_info(session, attempt),
        "finished_at": attempt.finished_at.isoformat(),
        "used_seconds": used_seconds(attempt),
        "points": points,
    }


# Który to arkusz, ile ma zadań i punktów; do list podejść. Bez nazwy nadanej przez ucznia, żeby
# było widać, z której matury jest wariant.
def sheet_info(session: Session, attempt: SheetAttempt) -> dict:
    exam = session.get(Exam, attempt.exam_id).code
    info = {
        "id": attempt.id,
        "exam": exam,
        "source": session.get(SourceKind, attempt.source_kind_id).name,
        "year": attempt.year,
        "month": attempt.month,
        "formula": attempt.formula,
        "variant_number": variant_number(
            session, session.get(SheetVariant, attempt.sheet_variant_id or 0)
        ),
    }
    if attempt.composition_key:
        entry, edition, items = load_edition(session, exam, attempt.composition_key)
        return info | edition_info(entry, edition) | {
            "tasks": len(items),
            "max_points": sum(item["task"]["max_points"] for item in items),
        }
    tasks, max_points = session.execute(
        select(func.count(), func.sum(Task.max_points)).where(
            Task.source_kind_id == attempt.source_kind_id,
            Task.year == attempt.year,
            Task.month == attempt.month,
            Task.formula == attempt.formula,
        )
    ).one()
    return info | {"tasks": tasks, "max_points": max_points}


@panel_router.get("/{attempt_id}")
def panel_attempt(attempt_id: int, session: Session = Depends(get_session)):
    attempt = session.get(SheetAttempt, attempt_id)
    if attempt is None or attempt.finished_at is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego arkusza."])
    student = session.get(Account, attempt.account_id).label
    return {**attempt_result(session, attempt), "variant_name": None, "student": student}


# W wariancie klucz z jego liczb, tych samych co na ekranie.
def sheet_keys(session: Session, exam: str, key: str, account: Account) -> list[dict]:
    saved = sheet_variant(session, exam, key, account)
    if composition := composition_of(key, saved):
        _, _, items = open_edition(session, exam, composition, account, saved)
        return edition_keys(items)
    _, tasks, variants = sheet_for_student(session, exam, key, account)
    return [
        {"task_id": task.id, "key": answer_key(shown)}
        for task, shown in zip(tasks, shown_tasks(session, tasks, variants), strict=True)
    ]


@panel_router.put("/{attempt_id}/tasks/{task_id}/points")
def set_admin_points(
    attempt_id: int, task_id: int, body: ManualPoints, session: Session = Depends(get_session)
):
    attempt = session.get(SheetAttempt, attempt_id)
    if attempt is None or attempt.finished_at is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego arkusza."])
    save_manual_points(session, attempt, task_id, "admin", body.points)
    return panel_attempt(attempt_id, session)
