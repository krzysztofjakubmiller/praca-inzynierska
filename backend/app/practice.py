import base64
import binascii
import json
import os
import random
import zlib
from collections.abc import Iterator
from datetime import UTC, datetime
from itertools import chain
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.accounts import current_account
from app.db import get_session
from app.equivalence import KINDS, equivalent, read_latex, reading_hint, same_with_unit
from app.figures import figures_text, figures_with_points
from app.formula_card import formula_card
from app.grading import (
    DYSCALCULIA_GENERAL_RULES,
    GENERAL_NOTES,
    PROMPT_VERSION,
    Grade,
    GradingUnavailable,
    Reply,
    StreamBroken,
    UnreadableSolution,
    answer_question,
    conversation_text,
    describe_task,
    grade,
    grade_conversation,
    judge_difficulty,
    show_solution,
    strong_models,
)
from app.models import (
    AiRequest,
    Account,
    Exam,
    Profile,
    ReviewCard,
    SheetAttempt,
    Solution,
    SourceKind,
    Task,
    TaskFilter,
    Topic,
    TopicFilter,
)
from app.profile import (
    CORRECTED_POINTS,
    READY_FOR_STUDENT,
    first_done_today,
    first_reviews,
    studied_topics,
    studied_without_card,
)
from app.reviews import (
    daily_limit,
    day_start,
    exam_start,
    sync_sheet_card,
    tomorrow,
    undo_sheet_card,
    update_card,
)
from app.variants import pick_version, task_with_variant

router = APIRouter(prefix="/api/practice")

CLOSED_FORMATS = ("wielokrotny-wybor", "prawda-falsz", "dobieranie", "dwa-wybory")


class SolutionIn(BaseModel):
    mode: Literal["cwiczenie", "losowe", "powtorka"]
    # Zadanie zamknięte: zaznaczona odpowiedź.
    answer: str | None = None
    # Zadanie otwarte: wpisane wyniki końcowe, w kolejności wyników z zasad oceniania.
    answers: list[str] | None = None
    # Liczby wariantu, który uczeń widział; puste przy oryginale.
    variant: dict | None = None
    # Uczeń chce zobaczyć rozwiązanie bez odpowiadania: 0 pkt, jak zła odpowiedź.
    gave_up: bool = False


class VariantIn(BaseModel):
    variant: dict | None = None


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class GradeIn(BaseModel):
    # „arkusz” tylko z solution_id: ocena zadania z oddanego arkusza na ekranie wyniku.
    mode: Literal["cwiczenie", "losowe", "powtorka", "arkusz"]
    answers: list[str] | None = None
    # Złe rozwiązanie, które już jest: kolejna ocena do niego, a liczy się najlepsza.
    solution_id: int | None = None
    # Zdjęcie albo obraz tablicy w base64, bez zapisu na dysku; albo rozwiązanie opisane na czacie.
    image: str | None = None
    image_type: Literal["image/jpeg", "image/png"] | None = None
    messages: list[ChatMessage] | None = Field(default=None, min_length=1, max_length=20)
    # Zdjęcie wysłane jako odpowiedź, zamiast wpisania wyniku: jedna próba, jak przy wpisaniu.
    photo_answer: bool = False
    # Uczeń kliknął, że odczyt się nie zgadza: czyta mocniejszy model. Bez nowego obrazu czyta
    # jeszcze raz ostatni obraz tego rozwiązania.
    strong: bool = False
    # Liczby wariantu, który uczeń rozwiązywał; przy solution_id liczą się te zapisane w bazie.
    variant: dict | None = None


class QuestionIn(BaseModel):
    # Cała rozmowa, bo serwer jej nie przechowuje; ostatnia wiadomość to nowe pytanie ucznia.
    messages: list[ChatMessage] = Field(min_length=1, max_length=20)
    # Przed sprawdzeniem odpowiedzi AI tylko podpowiada, bez zdradzania wyniku.
    checked: bool
    # Zdjęcie albo obraz tablicy przy ostatniej wiadomości, tylko jako kontekst, bez oceny.
    image: str | None = None
    image_type: Literal["image/jpeg", "image/png"] | None = None
    # Uczeń kliknął, że odczyt obrazu się nie zgadza: od tej chwili rozmowa idzie do
    # mocniejszego modelu. Domyślnie tańszy, bo większość pytań to drobne dopytania.
    strong: bool = False
    # Liczby wariantu, żeby Konduktor mówił o tych samych liczbach, które widzi uczeń.
    variant: dict | None = None
    solution_id: int | None = None


class FeedbackIn(BaseModel):
    feedback: Literal["zgadzam-sie", "nie-zgadzam-sie", "pomoglo", "nie-pomoglo"]
    comment: str | None = Field(default=None, max_length=2000)


class ReadIn(BaseModel):
    kind: str
    text: str


class DemoAnswer(BaseModel):
    answer: str


class RatingIn(BaseModel):
    rating: Literal["latwy", "sredni", "trudny", "bardzo-trudny"]


def load_task(session: Session, task_id: int) -> Task:
    task = session.scalar(select(Task).where(Task.id == task_id, READY_FOR_STUDENT))
    if task is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego zadania."])
    return task


# Klucz do tego, co uczeń widział. Przy wariancie z generatora litery mogą się różnić od
# oryginału, więc sprawdzanie zawsze idzie przez tę funkcję, a nie wprost przez task.answer.
def answer_key(task: Task) -> str:
    return task.answer


# Kolejność zadań w temacie: najnowszy arkusz pierwszy, w jednym arkuszu jak w arkuszu.
# Pozycja w tej kolejności to numer zadania w temacie. Liczy się go przy odczycie, a nie
# zapisuje, więc po imporcie albo przeniesieniu zadania numery przesuwają się bez dziur.
TOPIC_ORDER = (
    Task.year.desc(),
    Task.month.desc(),
    Task.formula.desc(),
    Task.source_kind_id,
    Task.number,
    Task.subnumber.nulls_first(),
)


def number_in_topic(session: Session, task: Task) -> int | None:
    ids = session.scalars(
        select(Task.id)
        .where(Task.topic_id == task.topic_id, READY_FOR_STUDENT)
        .order_by(*TOPIC_ORDER)
    ).all()
    return ids.index(task.id) + 1 if task.id in ids else None


# Zadanie, które widział uczeń. Liczby wariantu wracają z przeglądarki, więc variants.py
# sprawdza, czy naprawdę pochodzą ze sprawdzonego szablonu tego zadania.
def shown_task(session: Session, task: Task, variant: dict | None) -> Task:
    if variant is None:
        return task
    try:
        return task_with_variant(session, task, variant)
    except ValueError:
        raise HTTPException(status_code=422, detail=["Nie ma takiego wariantu zadania."]) from None


# W powtórce wersja zadania, której uczeń jeszcze nie robił: oryginał albo wariant.
# Przy otwartych konduktor ocenia według treści i zasad wariantu.
# Ziarno z ucznia, zadania i terminu karty: po odświeżeniu strony wersja zostaje ta sama,
# a po ocenie trudności (nowy termin) przychodzi inna.
def review_variant(session: Session, account: Account, task: Task) -> dict | None:
    card = session.get(ReviewCard, (account.id, task.id))
    seed = zlib.crc32(f"{account.id}-{task.id}-{card.due.isoformat() if card else ''}".encode())
    done = session.scalars(
        select(Solution.variant).where(
            Solution.account_id == account.id, Solution.task_id == task.id
        )
    ).all()
    return pick_version(session, task, seed, done)


# Zadanie bez klucza, w postaci do pokazania uczniowi, z liczbami wariantu, jeśli jest.
def task_for_student(session: Session, task: Task, variant: dict | None = None) -> dict:
    task = shown_task(session, task, variant)
    topic = session.get(Topic, task.topic_id)
    shown = {
        "id": task.id,
        "exam": session.get(Exam, task.exam_id).code,
        "topic": topic.code,
        "topic_name": topic.name,
        "topic_number": topic.number,
        "number_in_topic": number_in_topic(session, task),
        "source": session.get(SourceKind, task.source_kind_id).name,
        "year": task.year,
        "formula": task.formula,
        "number": task.number,
        "subnumber": task.subnumber,
        "max_points": task.max_points,
        "content": task.content,
        "answer_format": task.answer_format,
        "choices": task.choices,
        "connector": task.connector,
        "figures": figures_with_points(task.figures),
        "variant": variant,
    }
    # Pola na wyniki końcowe, bez wyników z klucza; zasad oceniania uczeń nie widzi wcale.
    # Na egzaminie nikt nie przypomina o jednostce, więc unit_required też zostaje na serwerze.
    if task.answer_format == "otwarte":
        shown["results"] = [
            {key: value for key, value in result.items() if key not in ("expected", "unit_required")}
            for result in (task.scoring or {}).get("results", [])
        ]
    return shown


def scored_points(task: Task, answer: str | None, answers: list[str] | None) -> int:
    if task.answer_format in CLOSED_FORMATS:
        if not answer:
            raise HTTPException(status_code=422, detail=["Zaznacz odpowiedź."])
        # Jak w arkuszu CKE: punkt tylko za całą odpowiedź, także w prawda-fałsz.
        return task.max_points if answer == answer_key(task) else 0
    results = task.scoring["results"]
    # Dowód bez oceny AI (uczeń pominął zdjęcie albo AI nie działa) nie dostaje punktów.
    if not results:
        return 0
    if answers is None or len(answers) != len(results):
        raise HTTPException(status_code=422, detail=["Wpisz wszystkie wyniki."])
    lost = [lost_points(given, result) for given, result in zip(answers, results)]
    # Części z własnymi punktami liczą się osobno; inaczej komplet tylko za wszystkie wyniki.
    if "part" in results[0]:
        return sum(
            max(result["points"] - points, 0)
            for result, points in zip(results, lost)
            if points is not None
        )
    if None in lost:
        return 0
    # Jak u CKE: jeden lub więcej błędów rachunkowych obniża ocenę o 1 punkt.
    return task.max_points - (1 if any(lost) else 0)


# Ile punktów kosztuje wynik: 0 za dobry, None za zły. Wynik w innej jednostce, np. 0,0028 m^2
# zamiast 28 cm^2, egzaminator uznaje za dobry. Gdy zasady wymagają jednostki, dobra liczba bez
# jednostki albo z niewłaściwą jednostką to dla CKE błąd rachunkowy, czyli 1 punkt.
def lost_points(given: str, result: dict) -> int | None:
    # W arkuszu, jak na egzaminie, można zostawić puste pole.
    if not given.strip():
        return None
    same = equivalent(given, result["expected"], result["kind"])
    # Podgląd pod polem nie pozwala wysłać nieczytelnego wpisu, więc tu to tylko zabezpieczenie.
    if same is None:
        raise HTTPException(
            status_code=422, detail=["Nie rozumiem zapisu wyniku. Wpisz go inaczej."]
        )
    if result["kind"] == "liczba" and same_with_unit(given, result["expected"]):
        return 0
    if not same:
        return None
    return 1 if result.get("unit_required") else 0


@router.get("/tasks/{task_id}", dependencies=[Depends(current_account)])
def get_task(task_id: int, session: Session = Depends(get_session)):
    return task_for_student(session, load_task(session, task_id))


@router.post("/tasks/{task_id}/solution")
def save_solution(
    task_id: int,
    body: SolutionIn,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    task = shown_task(session, load_task(session, task_id), body.variant)
    solution = Solution(
        account_id=account.id,
        task_id=task.id,
        mode=body.mode,
        variant=body.variant,
        answer=body.answer if task.answer_format in CLOSED_FORMATS and not body.gave_up else None,
        points=0 if body.gave_up else scored_points(task, body.answer, body.answers),
        open_answer=(
            {
                "answers": [] if body.gave_up else body.answers or [],
                "checked": (
                    "program" if task.scoring["results"] and not body.gave_up else "bez-oceny"
                ),
            }
            if task.answer_format == "otwarte"
            else None
        ),
    )
    session.add(solution)
    session.commit()
    # Który wpisany wynik jest dobry, żeby pole zrobiło się zielone albo czerwone.
    correct = None
    if task.answer_format == "otwarte" and task.scoring["results"] and not body.gave_up:
        correct = [
            lost_points(given, result) == 0
            for given, result in zip(body.answers, task.scoring["results"])
        ]
    return {
        "id": solution.id,
        "points": solution.points,
        "max_points": task.max_points,
        "answer": answer_key(task),
        "correct": correct,
    }


# Dzienny budżet ucznia na AI w dolarach, liczony z kosztu zapisanego przy każdym zapytaniu,
# także oceny trudności w tle, bo też kosztuje. Koszt znamy dopiero po odpowiedzi, więc ostatnie
# zapytanie może budżet trochę przekroczyć. Konta z AI_UNLIMITED_EMAILS (adresy po przecinku
# w zmiennej środowiskowej, bo repozytorium jest publiczne) nie mają limitu.
AI_DAILY_BUDGET = 0.10
AI_UNAVAILABLE = "Usługi AI chwilowo nie działają. Spróbuj później."
# Ile wersji tablicy dostaje Konduktor, gdy przyszła nowa: obecną i poprzednie. W testach na
# rozmowach z poprawianą tablicą więcej wersji nie poprawiło odpowiedzi.
BOARD_VERSIONS = 2


def check_ai_budget(session: Session, account: Account) -> None:
    unlimited = os.environ.get("AI_UNLIMITED_EMAILS", "").lower().split(",")
    unlimited = [email.strip() for email in unlimited]
    if account.email.lower() in unlimited:
        return
    spent = session.scalar(
        select(func.coalesce(func.sum(AiRequest.cost), 0)).where(
            AiRequest.account_id == account.id,
            AiRequest.created_at >= day_start(),
        )
    )
    if spent >= AI_DAILY_BUDGET:
        raise HTTPException(
            status_code=429, detail=["Dzisiejszy limit pytań do AI się skończył. Wróć jutro."]
        )


def task_for_ai(session: Session, task_id: int, account: Account) -> Task:
    task = load_task(session, task_id)
    check_ai_budget(session, account)
    return task


def scoring_text(task: Task) -> str:
    scoring = task.scoring["rules"]
    if task.scoring.get("notes"):
        scoring += "\n\nUwagi:\n" + task.scoring["notes"]
    return scoring


# Przy wariancie rozwiązania CKE mają liczby oryginału, ale pokazują metodę i sposób liczenia,
# więc model je dostaje, z treścią oryginału i ostrzeżeniem, żeby wynik brał z wariantu.
def solutions_text(task: Task, original: Task | None = None) -> str:
    text = "".join(
        f"\n\nPrzykładowe rozwiązanie CKE ({solution['name']}):\n{solution['content']}"
        for solution in task.solutions or []
    )
    if not text or original is None:
        return text
    return (
        "\n\nUwaga: uczeń rozwiązuje wariant zadania z innymi liczbami niż oryginał z arkusza. "
        "Przykładowe rozwiązania CKE poniżej są do oryginału, więc ich liczby i wyniki są dla "
        "tego wariantu nieaktualne. Korzystaj z nich tylko jako wzoru metody i zasad oceniania; "
        "wyniki licz z danych wariantu podanych wyżej."
        f"\n\nTreść oryginału, do którego są te rozwiązania:\n{original.content}" + text
    )


def learning_difficulties(session: Session, account: Account) -> str:
    profile = session.get(Profile, account.id)
    return profile.learning_difficulties if profile else "brak"


# Jedyne miejsce, z którego zasady dla specyficznych trudności i dyskalkulii trafiają do modelu.
# Model widzi tylko wysłany tekst, więc bez opinii ucznia nie dowie się, że te zasady istnieją.
def grading_text(task: Task, difficulties: str) -> str:
    special = []
    if difficulties == "dyskalkulia":
        special.append(
            "Ocena prac osób ze stwierdzoną dyskalkulią, zasady ogólne:\n"
            + DYSCALCULIA_GENERAL_RULES
        )
        if task.dyscalculia:
            entry = [task.dyscalculia.get("rules"), task.dyscalculia.get("notes")]
            special.append(
                "Ocena prac osób ze stwierdzoną dyskalkulią, to zadanie:\n"
                + "\n".join(part for part in entry if part)
            )
    if difficulties in ("specyficzne", "dyskalkulia") and task.specific_difficulties:
        special.append(
            "Kryteria uwzględniające specyficzne trudności w uczeniu się matematyki:\n"
            + task.specific_difficulties
        )
    standard = scoring_text(task) + "\n\nUwagi ogólne:\n" + GENERAL_NOTES
    if not special:
        return standard
    return "\n\n".join(
        [
            "Ten uczeń ma opinię o trudnościach w uczeniu się. Poniższe zasady mają pierwszeństwo "
            "przed zasadami standardowymi, które obowiązują we wszystkim, czego te zasady "
            "nie zmieniają.",
            *special,
            "Zasady standardowe:\n" + standard,
        ]
    )


# Zadanie z poprawną odpowiedzią jako tekst dla modelu: otwarte z zasadami oceniania CKE,
# zamknięte z odpowiedziami do wyboru (zasad oceniania nie mają). original tylko przy wariancie.
def task_for_model(task: Task, original: Task | None = None) -> str:
    content = task.content + figures_text(task.figures)
    if task.answer_format == "otwarte":
        solutions = solutions_text(task, original)
        return describe_task(content, scoring_text(task), task.answer, solutions)
    choices = "\n".join(f"{label}. {text}" for label, text in task.choices.items())
    text = f"Treść zadania:\n{content}\n\nOdpowiedzi do wyboru:\n{choices}"
    if task.connector:
        text += f"\n\nTekst między kolumnami do dobrania: {task.connector}"
    key = answer_key(task)
    if task.answer_format == "prawda-falsz":
        key += " (P albo F dla kolejnych zdań)"
    if task.answer_format == "dwa-wybory":
        key += " (A albo B w pierwszym zdaniu, C albo D w drugim)"
    return text + f"\n\nPoprawna odpowiedź: {key}"


# task albo exercise_key: zadanie z arkusza albo zadanie przykładowe z teorii.
def save_ai_request(
    session: Session,
    account: Account,
    task: Task | None,
    kind: str,
    reply: Reply,
    image: bytes | None = None,
    image_type: str | None = None,
    text: str | None = None,
    solution: Solution | None = None,
    exercise_key: str | None = None,
) -> AiRequest:
    request = AiRequest(
        account_id=account.id,
        task_id=task.id if task else None,
        exercise_key=exercise_key,
        solution_id=solution.id if solution else None,
        kind=kind,
        image=image,
        image_type=image_type,
        text=text,
        reply=reply.text,
        model=reply.model,
        failed_models=reply.failed,
        prompt_version=PROMPT_VERSION,
        input_tokens=reply.input_tokens,
        output_tokens=reply.output_tokens,
        cost=reply.cost,
        seconds=reply.seconds,
    )
    session.add(request)
    session.flush()
    return request


# Ocena zdjęcia, tablicy albo opisu z czatu według zasad CKE. Przy nieczytelnym zdjęciu zapisuje
# się samo zapytanie, bez rozwiązania, więc uczeń nie traci próby. shown to zadanie z liczbami,
# które widzi uczeń; original tylko przy wariancie.
def grade_by_ai(
    session: Session,
    account: Account,
    shown: Task,
    original: Task | None,
    image: bytes | None,
    image_type: str | None,
    messages: list[ChatMessage] | None = None,
    solution: Solution | None = None,
    strong: bool = False,
) -> Grade:
    task = (
        shown.content + figures_text(shown.figures),
        grading_text(shown, learning_difficulties(session, account)),
        shown.answer,
        shown.max_points,
    )
    solutions = solutions_text(shown, original)
    try:
        if messages:
            return grade_conversation(
                *task,
                [message.model_dump() for message in messages],
                solutions=solutions,
                result_shown=solution is not None,
            )
        return grade(
            *task,
            image=image,
            image_type=image_type,
            solutions=solutions,
            models=strong_models() if strong else None,
        )
    except GradingUnavailable:
        raise HTTPException(status_code=503, detail=[AI_UNAVAILABLE]) from None
    except UnreadableSolution as unreadable:
        save_ai_request(
            session, account, shown, "ocena", unreadable.reply, image, image_type,
            solution=solution,
        )
        session.commit()
        raise HTTPException(
            status_code=422,
            detail=["Nie da się odczytać rozwiązania. Wyślij wyraźniejsze zdjęcie."],
        ) from None


def chat_text(messages: list[ChatMessage] | None) -> str | None:
    return conversation_text([message.model_dump() for message in messages]) if messages else None


# Pytanie zamiast oceny. Zapisuje się samo zapytanie, bez rozwiązania, więc uczeń nie traci próby.
def grading_question(
    session: Session, account: Account, task: Task, result: Grade, messages: list[ChatMessage]
) -> dict:
    save_ai_request(
        session, account, task, "dopytanie", result.reply, text=chat_text(messages)
    )
    session.commit()
    return {"question": result.question}


# Pola oceny AI w Solution.open_answer.
def ai_answer(result: Grade) -> dict:
    return {"checked": "ai", "model": result.model, "reading": result.reading}


# Odpowiedź oddana jako zdjęcie (photo) albo opis na czacie (chat), zamiast wpisania wyniku:
# ostateczna, bez kolejnych ocen. told: opis na czacie po złym wyniku, też oceniany raz, bo
# z wyjaśnieniem oceny dałoby się go po prostu poprawić.
def sent_as(solution: Solution | None) -> dict:
    given = (solution and solution.open_answer) or {}
    return {kind: given.get(kind, False) for kind in ("photo", "chat", "told")}


def last_graded_image(session: Session, solution: Solution) -> AiRequest | None:
    return session.scalar(
        select(AiRequest)
        .where(
            AiRequest.solution_id == solution.id,
            AiRequest.kind == "ocena",
            AiRequest.image.is_not(None),
        )
        .order_by(AiRequest.id.desc())
        .limit(1)
    )


# Czy ostatni obraz tego rozwiązania może jeszcze przeczytać mocniejszy model.
def can_reread(session: Session, solution: Solution) -> bool:
    if (solution.open_answer or {}).get("checked") != "ai":
        return False
    last = last_graded_image(session, solution)
    return last is not None and last.model != strong_models()[0]


# Zły wynik, dowód, zdjęcie albo opis zamiast wpisanego wyniku: rozwiązanie ocenia AI.
# Zdjęcie zostaje w ai_request do analizy w pracy, w rozwiązaniu jest tylko odczyt.
@router.post("/tasks/{task_id}/grade")
def grade_solution(
    task_id: int,
    body: GradeIn,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    from app.sheet_compositions import task_from_solution

    solution = None
    variant = body.variant
    reread = body.strong and body.image is None and body.messages is None
    if body.solution_id is not None:
        solution = session.get(Solution, body.solution_id)
        if solution is None or solution.account_id != account.id or solution.task_id != task_id:
            raise HTTPException(status_code=404, detail=["Nie ma takiego rozwiązania."])
        given = sent_as(solution)
        final = given["photo"] or given["chat"] or (given["told"] and body.messages)
        if final and not reread:
            raise HTTPException(status_code=409, detail=["Ta odpowiedź jest już oceniona."])
        variant = solution.variant
    stored = task_from_solution(session, solution)
    task = task_for_ai(session, task_id, account) if stored is None else stored
    if stored is not None:
        check_ai_budget(session, account)
    shown = stored if stored is not None else shown_task(session, task, variant)
    if shown.answer_format != "otwarte":
        raise HTTPException(status_code=422, detail=["AI ocenia tylko zadania otwarte."])
    if reread:
        if solution is None or not can_reread(session, solution):
            raise HTTPException(
                status_code=409, detail=["Tego zdjęcia nie da się już przeczytać jeszcze raz."]
            )
        last = last_graded_image(session, solution)
        image, image_type = last.image, last.image_type
    elif (body.image is None) == (body.messages is None):
        raise HTTPException(status_code=422, detail=["Wyślij zdjęcie albo opis rozwiązania."])
    else:
        image, image_type = decoded_image(body.image), body.image_type
    original = task if variant and stored is None else None
    result = grade_by_ai(
        session, account, shown, original, image, image_type, body.messages, solution, body.strong
    )
    if result.question:
        return grading_question(session, account, task, result, body.messages)
    if solution is None:
        solution = Solution(
            account_id=account.id,
            task_id=task.id,
            mode=body.mode,
            points=result.points,
            open_answer={"answers": body.answers or []}
            | ({"photo": True} if body.photo_answer else {})
            | ({"chat": True} if body.messages else {}),
            variant=variant,
        )
        session.add(solution)
    elif body.messages:
        solution.open_answer = solution.open_answer | {"told": True}
    # Uczeń może wytłumaczyć się i wysłać lepsze zdjęcie po złej ocenie tablicy, więc kolejna
    # ocena nie obniża punktów. W rozwiązaniu zostaje odczyt z najlepszej oceny.
    if result.points >= solution.points:
        solution.points = result.points
        solution.open_answer = solution.open_answer | ai_answer(result)
    if solution.sheet_attempt_id:
        attempt = session.get(SheetAttempt, solution.sheet_attempt_id)
        sync_sheet_card(session, attempt, task, solution)
    session.flush()
    request = save_ai_request(
        session, account, task, "ocena", result.reply, image, image_type,
        chat_text(body.messages), solution,
    )
    session.commit()
    return {
        "id": solution.id,
        "request_id": request.id,
        "points": solution.points,
        "max_points": task.max_points,
        "answer": answer_key(shown),
        "explanation": result.explanation,
        "reading": result.reading,
        "can_reread": can_reread(session, solution),
        **sent_as(solution),
    }


def decoded_image(image: str | None) -> bytes | None:
    try:
        return base64.b64decode(image, validate=True) if image else None
    except binascii.Error:
        raise HTTPException(status_code=422, detail=["Nie udało się odczytać zdjęcia."]) from None


def sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


# Odpowiedź AI kawałkami jako Server-Sent Events: zdarzenia delta z tekstem, na końcu done
# z request_id albo error, gdy odpowiedź urwie się w trakcie. Pierwszy kawałek czeka się na
# niego przed startem strumienia, żeby przy braku działającego modelu uczeń dostał zwykły
# błąd HTTP, a nie strumień z samym błędem.
def streamed_answer(
    parts: Iterator[str | Reply],
    session: Session,
    account: Account,
    task: Task | None,
    kind: str,
    text: str | None = None,
    image: bytes | None = None,
    image_type: str | None = None,
    exercise_key: str | None = None,
    solution: Solution | None = None,
) -> StreamingResponse:
    try:
        first = next(parts)
    except GradingUnavailable:
        raise HTTPException(status_code=503, detail=[AI_UNAVAILABLE]) from None

    def events():
        try:
            for part in chain([first], parts):
                if isinstance(part, Reply):
                    # Wpis powstaje dopiero z pełną odpowiedzią; urwana nie zostawia śladu.
                    request = save_ai_request(
                        session, account, task, kind, part, image, image_type, text,
                        solution=solution, exercise_key=exercise_key,
                    )
                    session.commit()
                    yield sse("done", {"request_id": request.id})
                else:
                    yield sse("delta", {"text": part})
        except StreamBroken:
            yield sse("error", {"message": "Odpowiedź urwała się w połowie. Spróbuj ponownie."})

    # Bez tych nagłówków pośrednik (np. na Renderze) mógłby zebrać całą odpowiedź przed wysłaniem.
    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# Odpowiedź ucznia, wynik sprawdzenia i ocena AI, jeśli była: bez tego Konduktor nie wie, do
# czego uczeń się odnosi, gdy pyta o swój wynik.
def attempt_text(session: Session, task: Task, solution: Solution) -> str:
    if solution.answer is not None:
        given = f"Odpowiedź zaznaczona przez ucznia: {solution.answer}"
    elif solution.open_answer and solution.open_answer["answers"]:
        given = "Wyniki wpisane przez ucznia: " + "; ".join(solution.open_answer["answers"])
    elif sent_as(solution)["photo"]:
        given = "Uczeń oddał zdjęcie rozwiązania zamiast wpisywać wynik."
    elif sent_as(solution)["chat"]:
        given = "Uczeń opisał rozwiązanie na czacie zamiast wpisywać wynik."
    else:
        given = "Uczeń nie wpisał wyniku końcowego."
    text = f"\n\n{given}\nPunkty po sprawdzeniu: {solution.points} z {task.max_points}"
    grades = session.scalars(
        select(AiRequest)
        .where(AiRequest.solution_id == solution.id, AiRequest.kind == "ocena")
        .order_by(AiRequest.id)
    )
    # Każda ocena, także słabsza od najlepszej: uczeń może pytać o którąkolwiek.
    for number, grade_request in enumerate(grades, 1):
        graded = json.loads(grade_request.reply)
        text += (
            f"\n\nOcena rozwiązania przez AI według zasad CKE nr {number}"
            f" ({graded['points']} pkt)."
            f"\nOdczyt rozwiązania: {graded['reading']}"
            f"\nWyjaśnienie oceny dla ucznia: {graded['explanation']}"
        )
    return text


# Pełne rozwiązanie krok po kroku, gdy uczeń o nie poprosi.
@router.post("/tasks/{task_id}/ai-solution")
def ai_solution(
    task_id: int,
    body: VariantIn | None = None,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    variant = body and body.variant
    original = task_for_ai(session, task_id, account)
    task = shown_task(session, original, variant)
    parts = show_solution(task_for_model(task, original if variant else None))
    return streamed_answer(parts, session, account, task, "rozwiazanie")


# „Dopytaj się”: pytanie ucznia o zadanie, z całą dotychczasową rozmową.
@router.post("/tasks/{task_id}/question")
def ask_about_task(
    task_id: int,
    body: QuestionIn,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    from app.sheet_compositions import task_from_solution
    from app.theory import notes_for_tutor

    latest = None
    if body.solution_id is not None:
        latest = session.get(Solution, body.solution_id)
        if latest is None or latest.account_id != account.id or latest.task_id != task_id:
            raise HTTPException(status_code=404, detail=["Nie ma takiego rozwiązania."])
    # Pytanie bez rozwiązania dopisuje się przy ocenie do następnego. Po ocenie tego rozwiązania
    # trafiłoby więc do nowej próby i utrudniło jej powtórkę.
    rated = latest if latest is not None and latest.rating is not None else None
    stored = task_from_solution(session, latest)
    original = task_for_ai(session, task_id, account) if stored is None else stored
    if stored is not None:
        check_ai_budget(session, account)
    variant = latest.variant if latest is not None else body.variant
    task = stored if stored is not None else shown_task(session, original, variant)
    if body.messages[-1].role != "user":
        raise HTTPException(status_code=422, detail=["Wpisz pytanie."])
    messages = [message.model_dump() for message in body.messages]
    described = task_for_model(task, original if variant and stored is None else None)
    exam = session.get(Exam, task.exam_id).code
    topic = session.get(Topic, task.topic_id)
    described += notes_for_tutor(exam, topic)
    described += formula_card(
        session,
        exam,
        topic.code,
        [message.content for message in body.messages if message.role == "user"],
    )
    if latest is None:
        latest = session.scalar(
            select(Solution)
            .where(Solution.account_id == account.id, Solution.task_id == task.id)
            .order_by(Solution.id.desc())
            .limit(1)
        )
    if body.checked and latest:
        described += attempt_text(session, task, latest)
    attached = decoded_image(body.image)
    image, image_type, previous = attached, body.image_type, None
    earlier = recent_images(session, account, task, latest, BOARD_VERSIONS - 1)
    if attached is None and earlier:
        image, image_type = earlier[0].image, earlier[0].image_type
        last = messages[-1]
        last["content"] = "(Obraz dołączony wcześniej, bez zmian.)\n" + last["content"]
    elif earlier:
        previous = [(request.image, request.image_type) for request in reversed(earlier)]
    parts = answer_question(
        described, messages, body.checked, image, image_type, previous, body.strong
    )
    # Zapisuje się tylko obraz dołączony do tej wiadomości, a nie powtórzony.
    return streamed_answer(
        parts, session, account, task, "pytanie", body.messages[-1].content,
        attached, body.image_type, solution=rated,
    )


# Ostatnie obrazy tej próby zadania, z pytań i ocen, od najnowszego. Najnowszy idzie z każdym
# pytaniem, żeby Konduktor mógł spojrzeć na tablicę zawsze, a nie tylko po zmianie. Przy nowej
# tablicy idą też poprzednie, żeby poprawkę ucznia odróżnił od swojej pomyłki. Próbę kończy
# ocena trudności, która przypisuje pytania do rozwiązania.
def recent_images(
    session: Session, account: Account, task: Task, solution: Solution | None, count: int
) -> list[AiRequest]:
    attempt = AiRequest.solution_id.is_(None)
    if solution is not None and solution.rating is None:
        attempt = attempt | (AiRequest.solution_id == solution.id)
    return session.scalars(
        select(AiRequest)
        .where(
            AiRequest.account_id == account.id,
            AiRequest.task_id == task.id,
            AiRequest.image.is_not(None),
            attempt,
        )
        .order_by(AiRequest.id.desc())
        .limit(count)
    ).all()


# Reakcja ucznia na ocenę, rozwiązanie albo odpowiedź AI, do analizy w pracy. Druga reakcja
# zastępuje pierwszą, bo komentarz dochodzi po kliknięciu.
@router.post("/ai-requests/{request_id}/feedback", status_code=204)
def give_feedback(
    request_id: int,
    body: FeedbackIn,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    request = session.get(AiRequest, request_id)
    if request is None or request.account_id != account.id:
        raise HTTPException(status_code=404, detail=["Nie ma takiego zapytania."])
    request.feedback = body.feedback
    request.feedback_comment = body.comment or None
    session.commit()


# Podgląd pod polem wyniku: jak serwer odczytał wpis, zanim uczeń go wyśle.
@router.post("/read")
def read_answer(body: ReadIn):
    if body.kind not in KINDS:
        raise HTTPException(status_code=422, detail=["Nieznany rodzaj wyniku."])
    shown = read_latex(body.text, body.kind)
    return {"latex": shown, "hint": None if shown else reading_hint(body.text, body.kind)}


# Tylko filtry z zadaniami gotowymi dla ucznia, inaczej wybór filtra dawałby pustą listę.
def topic_filters(session: Session, topic_id: int) -> list[dict]:
    with_tasks = (
        select(TaskFilter.filter_id)
        .join(Task, Task.id == TaskFilter.task_id)
        .where(READY_FOR_STUDENT)
    )
    rows = session.scalars(
        select(TopicFilter)
        .where(TopicFilter.topic_id == topic_id, TopicFilter.id.in_(with_tasks))
        .order_by(TopicFilter.number)
    )
    return [{"code": row.code, "name": row.name} for row in rows]


# Zadanie jest zrobione dopiero po rozwiązaniu oryginału; sam wariant go nie skreśla.
def solved_originals(account: Account) -> Select:
    return select(Solution.task_id).where(
        Solution.account_id == account.id, Solution.variant.is_(None)
    )


# Ćwiczenie tematu losowo daje zadania, których uczeń jeszcze nie robił. Pominięte niedawno
# zadania (frontend pamięta ostatnie 3) wracają dopiero wtedy, gdy innych nierobionych już nie ma.
# Po kolei daje zadanie o następnym numerze po tym, które uczeń właśnie skończył, także zrobione
# wcześniej, bo uczeń idzie po liście. Bez poprzedniego zadania albo za końcem listy daje pierwsze
# nierobione.
@router.get("/topic/{exam}/{topic}/next")
def next_in_topic(
    exam: str,
    topic: str,
    skipped: list[int] = Query(default=[]),
    filters: list[str] = Query(default=[]),
    order: Literal["losowo", "po-kolei"] = "losowo",
    after: int | None = None,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    topic_id = session.scalar(
        select(Topic.id).join(Exam).where(Exam.code == exam, Topic.code == topic)
    )
    if topic_id is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego tematu."])
    checked = select(Task.id).where(Task.topic_id == topic_id, READY_FOR_STUDENT)
    if filters:
        checked = checked.where(
            Task.id.in_(
                select(TaskFilter.task_id)
                .join(TopicFilter)
                .where(TopicFilter.topic_id == topic_id, TopicFilter.code.in_(filters))
            )
        )
    total = session.scalar(select(func.count()).select_from(checked.subquery()))
    unsolved = []
    if topic not in studied_topics(session, account.id, exam):
        unsolved = session.scalars(checked.where(Task.id.not_in(solved_originals(account)))).all()
    if order == "po-kolei":
        ordered = session.scalars(checked.order_by(*TOPIC_ORDER)).all()
        following = ordered[ordered.index(after) + 1 :] if after in ordered else []
        first_unsolved = next((task_id for task_id in ordered if task_id in unsolved), None)
        task_id = following[0] if following else first_unsolved
    else:
        candidates = [task_id for task_id in unsolved if task_id not in skipped] or unsolved
        task_id = random.choice(candidates) if candidates else None
    task = session.get(Task, task_id) if task_id else None
    return {
        "task": task_for_student(session, task) if task else None,
        "left": len(unsolved),
        "total": total,
        "filters": topic_filters(session, topic_id),
    }


# Wszystkie zadania tematu z ostatnim wynikiem ucznia i dniem powrotu w powtórkach, żeby uczeń
# mógł wybrać konkretne zadanie zamiast losowego.
@router.get("/topic/{exam}/{topic}/tasks")
def tasks_in_topic(
    exam: str,
    topic: str,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    found = session.scalar(
        select(Topic).join(Exam).where(Exam.code == exam, Topic.code == topic)
    )
    if found is None:
        raise HTTPException(status_code=404, detail=["Nie ma takiego tematu."])
    rows = session.execute(
        select(Task, SourceKind.name)
        .join(SourceKind, SourceKind.id == Task.source_kind_id)
        .where(Task.topic_id == found.id, READY_FOR_STUDENT)
        .order_by(*TOPIC_ORDER)
    ).all()
    ids = [task.id for task, _ in rows]
    last_points: dict[int, int] = {}
    for task_id, points in session.execute(
        select(Solution.task_id, CORRECTED_POINTS)
        .outerjoin(SheetAttempt, SheetAttempt.id == Solution.sheet_attempt_id)
        .where(
            Solution.account_id == account.id,
            Solution.task_id.in_(ids),
            Solution.variant.is_(None),
        )
        .order_by(Solution.id.desc())
    ):
        last_points.setdefault(task_id, points)
    due = dict(
        session.execute(
            select(ReviewCard.task_id, ReviewCard.due).where(
                ReviewCard.account_id == account.id, ReviewCard.task_id.in_(ids)
            )
        ).all()
    )
    if topic in studied_topics(session, account.id, exam):
        for task, _ in rows:
            last_points.setdefault(task.id, task.max_points)
        today = first_reviews(session, account.id, exam).get(topic)
        if today:
            due[today] = datetime.now(UTC)
    task_filters: dict[int, list[str]] = {}
    for task_id, code in session.execute(
        select(TaskFilter.task_id, TopicFilter.code)
        .join(TopicFilter)
        .where(TaskFilter.task_id.in_(ids))
        .order_by(TopicFilter.number)
    ):
        task_filters.setdefault(task_id, []).append(code)
    return {
        "topic": {"code": found.code, "name": found.name, "number": found.number},
        "filters": topic_filters(session, found.id),
        "tasks": [
            {
                "id": task.id,
                "number_in_topic": position,
                "source": source,
                "year": task.year,
                "formula": task.formula,
                "number": task.number,
                "subnumber": task.subnumber,
                "max_points": task.max_points,
                "points": last_points.get(task.id),
                "due": due[task.id].isoformat() if task.id in due else None,
                "filters": task_filters.get(task.id, []),
            }
            for position, (task, source) in enumerate(rows, start=1)
        ],
    }


RATING_ORDER = ["latwy", "sredni", "trudny", "bardzo-trudny"]


# Model może ocenę tylko utrudnić, więc z dwóch ocen wygrywa trudniejsza.
def harder(rating: str, other: str) -> str:
    return max(rating, other, key=RATING_ORDER.index)


# Pytania i pokazane rozwiązanie przy tej próbie zadania: te, których nie przypisano jeszcze
# do ocenionego rozwiązania. Pytać można przed sprawdzeniem i po nim, więc czas powstania
# rozwiązania nie wyznacza granicy.
def ai_help(session: Session, solution: Solution) -> list[AiRequest]:
    return session.scalars(
        select(AiRequest)
        .where(
            AiRequest.account_id == solution.account_id,
            AiRequest.task_id == solution.task_id,
            AiRequest.kind.in_(["pytanie", "rozwiazanie"]),
            AiRequest.solution_id.is_(None),
        )
        .order_by(AiRequest.id)
    ).all()


# Rozmowa odtworzona z zapisanych zapytań: przy pytaniu zapisuje się tylko ostatnia
# wiadomość ucznia, a przy rozwiązaniu sama prośba.
def conversation(requests: list[AiRequest]) -> list[dict]:
    messages = []
    for request in requests:
        question = request.text if request.kind == "pytanie" else "Pokaż rozwiązanie krok po kroku."
        # Obrazu nie wysyła się drugi raz, ale model ma wiedzieć, że był.
        if request.image or request.image_file:
            question += "\n[Do tej wiadomości uczeń dołączył obraz.]"
        messages.append({"role": "user", "content": question})
        messages.append({"role": "assistant", "content": request.reply})
    return messages


@router.post("/solutions/{solution_id}/rating")
def rate_solution(
    solution_id: int,
    body: RatingIn,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    solution = session.get(Solution, solution_id)
    if solution is None or solution.account_id != account.id:
        raise HTTPException(status_code=404, detail=["Nie ma takiego rozwiązania."])
    # Ocena przesuwa termin powtórki, więc drugi raz policzyłaby to samo rozwiązanie podwójnie.
    if solution.rating is not None:
        raise HTTPException(status_code=409, detail=["To rozwiązanie ma już ocenę."])
    task = session.get(Task, solution.task_id)
    # „Łatwe” i „średnie” liczą się w powtórkach jak udane i zadanie wraca dopiero po dłuższym
    # czasie. „Średnie” zostaje, gdy zabrakło niewiele, np. jednostki przy dobrym wyniku.
    points = session.scalar(
        select(CORRECTED_POINTS)
        .select_from(Solution)
        .outerjoin(SheetAttempt, SheetAttempt.id == Solution.sheet_attempt_id)
        .where(Solution.id == solution.id)
    )
    if points < task.max_points and body.rating == "latwy":
        raise HTTPException(status_code=422, detail=["Łatwe może być tylko zadanie z pełnymi punktami."])
    if points * 2 <= task.max_points and body.rating == "sredni":
        raise HTTPException(
            status_code=422, detail=["Średnie może być tylko zadanie z więcej niż połową punktów."]
        )
    solution.student_rating = body.rating
    solution.rating = body.rating
    help_requests = ai_help(session, solution)
    for request in help_requests:
        request.solution_id = solution.id
    if any(request.kind == "rozwiazanie" for request in help_requests):
        solution.rating = harder(solution.rating, "trudny")
    if help_requests:
        # Szablon mógł się zmienić od rozwiązania; wtedy AI dostaje oryginał.
        try:
            shown = task_with_variant(session, task, solution.variant) if solution.variant else task
        except ValueError:
            shown = task
        try:
            reply = judge_difficulty(
                task_for_model(shown, task if shown is not task else None)
                + attempt_text(session, shown, solution),
                conversation(help_requests),
                body.rating,
                help_requests[-1].model,
            )
            save_ai_request(session, account, task, "ocena-trudnosci", reply, solution=solution)
            if reply.data["rating"] in RATING_ORDER:
                solution.rating = harder(solution.rating, reply.data["rating"])
        # Bez odpowiedzi modelu zostaje ocena ucznia, z minimum po pokazanym rozwiązaniu.
        except GradingUnavailable:
            pass
    # Zadanie z arkusza mogło już samo trafić do powtórek; ocena ucznia zastępuje tamtą.
    attempt = session.get(SheetAttempt, solution.sheet_attempt_id or 0)
    if attempt is None or undo_sheet_card(session, attempt, task.id):
        card = update_card(session, account.id, task.id, solution.rating, datetime.now(UTC))
    else:
        card = session.get(ReviewCard, (account.id, task.id))
    session.commit()
    exam = session.get(Exam, task.exam_id).code
    return {
        "due": card.due.isoformat(),
        "after_exam": card.due >= exam_start(session, account.id, exam),
    }


# Karty ucznia z jednego egzaminu, tylko z zadań, które wciąż są sprawdzone.
def cards_of(account: Account, exam: str) -> Select:
    return (
        select(ReviewCard)
        .join(Task, Task.id == ReviewCard.task_id)
        .join(Exam, Exam.id == Task.exam_id)
        .where(
            ReviewCard.account_id == account.id,
            Exam.code == exam,
            READY_FOR_STUDENT,
        )
    )


# Wszystkie zadania z tematów zaznaczonych przez korepetytora, które nie miały jeszcze powtórki.
def studied_tasks(session: Session, account: Account, exam: str, topics: list[str]) -> list[int]:
    found = studied_without_card(session, account.id, exam)
    if topics:
        found = found.where(Topic.code.in_(topics))
    return list(session.scalars(found))


def without_skipped(task_ids: list[int], skipped: list[int]) -> list[int]:
    return [task_id for task_id in task_ids if task_id not in skipped] or task_ids


# Najpierw zadania na dziś, najdawniej zaległe pierwsze, najwyżej tyle, ile pozwala dzienny limit
# z profilu. Potem, już poza limitem, kilka nowych zadań z tematów przerobionych z korepetytorem
# („extra”). Po nich („more”) zadania z najbliższym terminem, bez końca, z pominięciem tych, które
# i tak nie wrócą przed maturą. Z tematem tylko jego karty, ale limit dzienny zostaje wspólny dla
# całego egzaminu.
@router.get("/reviews/{exam}/next")
def next_review(
    exam: str,
    more: bool = False,
    topic: str | None = None,
    skipped: list[int] = Query(default=[]),
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    cards = cards_of(account, exam)
    if topic:
        cards = cards.join(Topic, Topic.id == Task.topic_id).where(Topic.code == topic)
    first = first_reviews(session, account.id, exam)
    extra = [task_id for code, task_id in first.items() if topic in (None, code)]
    unseen = studied_tasks(session, account, exam, [topic] if topic else [])
    total = session.scalar(select(func.count()).select_from(cards.subquery())) + len(unseen)
    limit = daily_limit(session, account.id)
    done_today = session.scalar(
        select(func.count())
        .select_from(Solution)
        .join(Task, Task.id == Solution.task_id)
        .join(Exam, Exam.id == Task.exam_id)
        .where(
            Solution.account_id == account.id,
            Solution.mode == "powtorka",
            Solution.created_at >= day_start(),
            Exam.code == exam,
            Task.id.not_in(list(first_done_today(session, account.id, exam))),
        )
    )
    cards_due = session.scalars(cards.where(ReviewCard.due < tomorrow()).order_by(ReviewCard.due))
    due = [card.task_id for card in cards_due]
    today = due[: max(0, limit - done_today)] + extra
    if more:
        upcoming = cards.where(
            ReviewCard.due >= tomorrow(),
            ReviewCard.due < exam_start(session, account.id, exam),
        )
        upcoming = upcoming.order_by(ReviewCard.due).limit(len(skipped) + 1)
        pool = due + extra + [card.task_id for card in session.scalars(upcoming)]
    else:
        pool = today
    shown = None
    if pool:
        task = session.get(Task, without_skipped(pool, skipped)[0])
        shown = task_for_student(session, task, review_variant(session, account, task))
    return {
        "task": shown,
        "extra": shown is not None and shown["id"] in extra,
        "cards": total,
        "left_today": len(today),
        "limit": limit,
    }


# Losowe daje tylko zadania z wybranych tematów, które uczeń już robił, także z tematów
# przerobionych z korepetytorem. Najpierw te, którym minął termin powtórki, a gdy takich nie ma,
# dowolne z jego kart.
@router.get("/random/{exam}")
def random_task(
    exam: str,
    topics: list[str] = Query(default=[]),
    skipped: list[int] = Query(default=[]),
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    cards = cards_of(account, exam)
    if topics:
        cards = cards.join(Topic, Topic.id == Task.topic_id).where(Topic.code.in_(topics))
    all_cards = session.scalars(cards).all()
    unseen = studied_tasks(session, account, exam, topics)
    due = [card.task_id for card in all_cards if card.due <= datetime.now(UTC)] + unseen
    pool = due or [card.task_id for card in all_cards]
    if not pool:
        return {"task": None, "cards": 0}
    task = session.get(Task, random.choice(without_skipped(pool, skipped)))
    return {"task": task_for_student(session, task), "cards": len(all_cards) + len(unseen)}


# Ile ostatnich rozwiązań tematu liczy się do skuteczności na mapie.
RECENT_SOLUTIONS = 20


# Postęp ucznia w każdym temacie egzaminu, w tej samej postaci co postęp na mapie we frontendzie.
@router.get("/progress/{exam}")
def progress(
    exam: str,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    totals = session.execute(
        select(Topic.code, func.count(Task.id), func.sum(Task.max_points))
        .join(Task, Task.topic_id == Topic.id)
        .join(Exam, Exam.id == Topic.exam_id)
        .where(Exam.code == exam, READY_FOR_STUDENT)
        .group_by(Topic.code)
    ).all()
    topics = {
        code: {
            "total": total,
            "points": points,
            "done": 0,
            "due": 0,
            "recent": {"attempts": 0, "correct": 0},
        }
        for code, total, points in totals
    }

    solutions = session.execute(
        select(
            Topic.code,
            Task.id,
            CORRECTED_POINTS,
            Task.max_points,
            Solution.created_at,
            Solution.variant.is_(None),
        )
        .join(Task, Task.id == Solution.task_id)
        .join(Topic, Topic.id == Task.topic_id)
        .join(Exam, Exam.id == Task.exam_id)
        .outerjoin(SheetAttempt, SheetAttempt.id == Solution.sheet_attempt_id)
        .where(
            Solution.account_id == account.id,
            Exam.code == exam,
            READY_FOR_STUDENT,
        )
        .order_by(Solution.created_at.desc())
    ).all()
    done: dict[str, set[int]] = {}
    for code, task_id, points, max_points, created_at, original in solutions:
        topic = topics[code]
        topic.setdefault("last_activity", created_at.isoformat())
        if original:
            done.setdefault(code, set()).add(task_id)
        if topic["recent"]["attempts"] < RECENT_SOLUTIONS:
            topic["recent"]["attempts"] += 1
            topic["recent"]["correct"] += points == max_points
    for code, task_ids in done.items():
        topics[code]["done"] = len(task_ids)

    due = session.execute(
        select(Topic.code, func.count())
        .select_from(ReviewCard)
        .join(Task, Task.id == ReviewCard.task_id)
        .join(Topic, Topic.id == Task.topic_id)
        .join(Exam, Exam.id == Task.exam_id)
        .where(
            ReviewCard.account_id == account.id,
            ReviewCard.due < tomorrow(),
            Exam.code == exam,
            READY_FOR_STUDENT,
        )
        .group_by(Topic.code)
    ).all()
    for code, count in due:
        topics[code]["due"] = count
    for code in first_reviews(session, account.id, exam):
        topics[code]["due"] += 1
    for code in studied_topics(session, account.id, exam):
        if code in topics:
            topics[code]["done"] = topics[code]["total"]
    return {"topics": topics, "last_station": solutions[0][0] if solutions else None}


# Zadanie na stronie demo, do zrobienia bez konta i bez zapisu. Wskazane źródłem, a nie id,
# bo id zadań w bazie lokalnej i na serwerze nie muszą być takie same.
DEMO_TASK = {"exam": "matura-podstawowa", "source": "maj", "year": 2026, "number": 4, "subnumber": None}


def demo_task(session: Session) -> Task:
    task = session.scalar(
        select(Task)
        .join(Exam, Exam.id == Task.exam_id)
        .join(SourceKind, SourceKind.id == Task.source_kind_id)
        .where(
            Exam.code == DEMO_TASK["exam"],
            SourceKind.code == DEMO_TASK["source"],
            Task.year == DEMO_TASK["year"],
            Task.number == DEMO_TASK["number"],
            Task.subnumber.is_not_distinct_from(DEMO_TASK["subnumber"]),
            READY_FOR_STUDENT,
        )
    )
    if task is None:
        raise HTTPException(status_code=404, detail=["Zadania demo jeszcze nie ma w bazie."])
    return task


@router.get("/demo")
def get_demo_task(session: Session = Depends(get_session)):
    return task_for_student(session, demo_task(session))


@router.post("/demo/check")
def check_demo_task(body: DemoAnswer, session: Session = Depends(get_session)):
    task = demo_task(session)
    return {
        "id": 0,
        "points": task.max_points if body.answer == answer_key(task) else 0,
        "max_points": task.max_points,
        "answer": answer_key(task),
    }
