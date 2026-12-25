import tomllib
from datetime import datetime
from functools import cache, lru_cache
from pathlib import Path
from typing import Annotated, Literal, get_args

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts import COOKIE, current_account, valid_session
from app.db import get_session
from app.equivalence import KINDS, equivalent
from app.figures import (
    Figure,
    figure_problems,
    figures_json,
    figures_text,
    figures_with_points,
)
from app.grading import answer_exercise_question
from app.models import Account, AiRequest, TheoryAnswer, Topic
from app.practice import (
    BOARD_VERSIONS,
    QuestionIn,
    check_ai_budget,
    decoded_image,
    streamed_answer,
)
from app.sheet_catalog import ExamCode

router = APIRouter(prefix="/api/theory")

# Notatki leżą w plikach TOML: backend/theory/<egzamin>/<temat>/<n>-<notatka>.toml, gdzie n to
# kolejność notatek w temacie. W TOML-u LaTeX w '''...''' nie wymaga podwajania ukośników.
THEORY = Path(__file__).parent.parent / "theory"
# Folder z notatkami dla wszystkich egzaminów. Leży w nim temat „fundamenty”: rzeczy bez swojej
# stacji na mapie, np. ułamki.
SHARED_EXAM = "wspolne"
# Przykładowe notatki, które można przeczytać bez konta. Resztę gość widzi tylko na liście.
OPEN_NOTES = {
    "wspolne/fundamenty/ulamki",
    "e8/bryly/pudelko",
    "matura-podstawowa/funkcja-kwadratowa/nierownosci-kwadratowe",
    "matura-podstawowa/trygonometria/trojkaty-szczegolne",
    "matura-rozszerzona/pochodna/styczna",
}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TextBlock(Strict):
    type: Literal["tekst"]
    text: str


# Metoda jako odcinek linii metra: każdy krok to przystanek.
class RouteBlock(Strict):
    type: Literal["kroki"]
    steps: list[str] = Field(min_length=2)


class ListBlock(Strict):
    type: Literal["lista"]
    items: list[str] = Field(min_length=1)


class TableBlock(Strict):
    type: Literal["tabela"]
    head: list[str]
    rows: list[list[str]] = Field(min_length=1)


# Szkic paraboli y = ax^2 + bx + c do nierówności z tym znakiem: część nad osią zielona, pod osią
# czerwona, rozwiązanie grubą kreską na osi. labels to podpisy miejsc zerowych od lewej.
class Sketch(Strict):
    a: float
    b: float
    c: float
    sign: Literal[">", ">=", "<", "<="]
    labels: list[str] = []


class SketchBlock(Sketch):
    type: Literal["szkic"]


# Przykład rozwiązany w notatce: treść, kolejne kroki, odpowiedź i rysunek obok kroków.
class Example(Strict):
    task: str
    steps: list[str] = Field(min_length=1)
    answer: str
    figure: Figure | None = None
    sketch: Sketch | None = None


class ExampleBlock(Example):
    type: Literal["przyklad"]


class FigureBlock(Strict):
    type: Literal["rysunek"]
    figure: Figure
    caption: str | None = None


Block = Annotated[
    TextBlock | RouteBlock | ListBlock | TableBlock | ExampleBlock | FigureBlock | SketchBlock,
    Field(discriminator="type"),
]


class Section(Strict):
    title: str
    # Krótka nazwa w spisie notatki (linia z przystankami); bez niej tytuł.
    short: str | None = None
    # Ramka ostrzeżenia, np. przy pułapkach.
    warning: bool = False
    blocks: list[Block] = Field(min_length=1)


class Exercise(Strict):
    title: str
    content: str
    kind: Literal[KINDS]
    # Poprawny wynik w LaTeX-u, tak jak expected w zasadach oceniania zadań otwartych.
    answer: str
    steps: list[str] = Field(min_length=1)
    # Zadanie z typowym błędem, o którym mówi notatka.
    trap: bool = False
    figure: Figure | None = None
    # Ten sam rodzaj zadania z innymi liczbami, rozwiązany krok po kroku nad ćwiczeniem.
    example: Example


class PracticeItem(Strict):
    content: str
    solution: str


# Para jak w podręczniku: przykład rozwiązany krok po kroku, a pod nim ćwiczenie tego samego
# rodzaju z podpunktami. Podpunktów nikt nie sprawdza, bo część to pytania „tak czy nie” albo
# „popraw błąd”; uczeń porównuje swój wynik z rozwiązaniem.
class Practice(Strict):
    title: str
    example: Example
    task: str
    items: list[PracticeItem] = Field(min_length=2)


class Note(Strict):
    title: str
    lead: str
    sections: list[Section] = Field(min_length=1)
    exercises: list[Exercise] = []
    practice: list[Practice] = []


def read_note(path: Path) -> Note:
    with open(path, "rb") as file:
        return Note.model_validate(tomllib.load(file))


# Egzaminy, z których notatek korzysta dany egzamin. Na rozszerzeniu obowiązuje też materiał
# podstawy i stoi przed trudniejszym, a fundamenty wspólne są wszędzie.
def note_exams(exam: str) -> list[str]:
    if exam == SHARED_EXAM:
        return [SHARED_EXAM]
    # Egzamin i temat przychodzą z adresu strony, a dalej są nazwami folderów na dysku.
    if exam not in get_args(ExamCode):
        raise HTTPException(status_code=404, detail=["Nie ma takiego egzaminu."])
    if exam == "matura-rozszerzona":
        return [SHARED_EXAM, "matura-podstawowa", exam]
    return [SHARED_EXAM, exam]


# Notatki tematu po kolei: (klucz, notatka), gdzie klucz to ścieżka pliku bez numeru. Ta sama
# notatka ma jeden klucz na wszystkich egzaminach, więc zrobione zadania liczą się wszędzie.
# Pliki zmieniają się tylko przy wdrożeniu, więc wystarczy przeczytać je raz.
@lru_cache(maxsize=300)
def topic_notes(exam: str, topic: str) -> list[tuple[str, Note]]:
    notes = []
    if topic not in exam_topics(exam):
        return notes
    for folder in [f"{name}/{topic}" for name in note_exams(exam)]:
        paths = sorted(
            (THEORY / folder).glob("*.toml"), key=lambda path: int(path.stem.split("-", 1)[0])
        )
        notes += [(f"{folder}/{path.stem.split('-', 1)[1]}", read_note(path)) for path in paths]
    return notes


# Tematy egzaminu, które mają notatki.
@cache
def exam_topics(exam: str) -> list[str]:
    topics = {folder.name for name in note_exams(exam) for folder in (THEORY / name).glob("*")}
    return sorted(topics)


def slug_of(key: str) -> str:
    return key.rsplit("/", 1)[1]


def find_note(exam: str, topic: str, slug: str) -> tuple[int, str, Note]:
    for position, (key, note) in enumerate(topic_notes(exam, topic)):
        if slug_of(key) == slug:
            return position, key, note
    raise HTTPException(status_code=404, detail=["Nie ma takiej notatki."])


def find_exercise(key: str) -> tuple[Note, Exercise]:
    parts = key.split("/")
    if len(parts) != 4 or not parts[3].isdigit():
        raise HTTPException(status_code=404, detail=["Nie ma takiego zadania."])
    exam, topic, slug, number = parts
    _, _, note = find_note(exam, topic, slug)
    if not 1 <= int(number) <= len(note.exercises):
        raise HTTPException(status_code=404, detail=["Nie ma takiego zadania."])
    return note, note.exercises[int(number) - 1]


# Błędy w notatce wychodzą w testach, a nie dopiero u ucznia: rysunki z tymi samymi
# sprawdzeniami co przy zadaniach i wyniki, które da się odczytać.
def note_problems(note: Note) -> list[str]:
    problems = []
    figures = [block.figure for section in note.sections for block in section.blocks
               if isinstance(block, (ExampleBlock, FigureBlock)) and block.figure]
    figures += [exercise.figure for exercise in note.exercises if exercise.figure]
    figures += [exercise.example.figure for exercise in note.exercises
                if exercise.example.figure]
    figures += [pair.example.figure for pair in note.practice if pair.example.figure]
    for figure in figures:
        problems += figure_problems(figure)
    for number, exercise in enumerate(note.exercises, 1):
        try:
            if not equivalent(exercise.answer, exercise.answer, exercise.kind):
                problems.append(f"zadanie {number}: wynik nie zgadza się sam ze sobą")
        except ValueError as error:
            problems.append(f"zadanie {number}: {error}")
    return problems


def account_or_guest(
    response: Response,
    token: str | None = Cookie(default=None, alias=COOKIE),
    session: Session = Depends(get_session),
) -> Account | None:
    if valid_session(session, token) is None:
        return None
    return current_account(response, token, session)


def check_note_access(account: Account | None, note_key: str) -> None:
    if account is None and note_key not in OPEN_NOTES:
        raise HTTPException(status_code=401, detail=["Zaloguj się, żeby otworzyć tę notatkę."])


def done_keys(session: Session, account: Account | None) -> set[str]:
    if account is None:
        return set()
    return set(
        session.scalars(
            select(TheoryAnswer.exercise_key).where(
                TheoryAnswer.account_id == account.id, TheoryAnswer.correct
            )
        )
    )


def note_summary(key: str, note: Note, done: set[str]) -> dict:
    return {
        "slug": slug_of(key),
        "title": note.title,
        "open": key in OPEN_NOTES,
        "exercises": len(note.exercises),
        "done": sum(f"{key}/{number}" in done for number in range(1, len(note.exercises) + 1)),
    }


def figure_json(figure: Figure | None) -> dict | None:
    if figure is None:
        return None
    shown = figure.model_dump(mode="json", by_alias=True, exclude_unset=True)
    return figures_with_points({"figure": shown})["figure"]


def block_json(block: Block | Example) -> dict:
    data = block.model_dump(mode="json", by_alias=True, exclude_unset=True)
    if isinstance(block, (Example, FigureBlock)):
        data["figure"] = figure_json(block.figure)
    return data


# Zbiór notatek egzaminu, temat po temacie.
@router.get("/{exam}")
def notes_in_exam(
    exam: str,
    account: Account | None = Depends(account_or_guest),
    session: Session = Depends(get_session),
):
    done = done_keys(session, account)
    return [
        {
            "topic": topic,
            "notes": [note_summary(key, note, done) for key, note in topic_notes(exam, topic)],
        }
        for topic in exam_topics(exam)
    ]


@router.get("/{exam}/{topic}")
def notes_in_topic(
    exam: str,
    topic: str,
    account: Account | None = Depends(account_or_guest),
    session: Session = Depends(get_session),
):
    done = done_keys(session, account)
    return [note_summary(key, note, done) for key, note in topic_notes(exam, topic)]


# Zadania bez wyniku: ten przychodzi dopiero po dobrym sprawdzeniu. Kroki rozwiązania są od
# razu, bo uczeń może je odsłonić, kiedy chce.
@router.get("/{exam}/{topic}/{slug}")
def get_note(
    exam: str,
    topic: str,
    slug: str,
    account: Account | None = Depends(account_or_guest),
    session: Session = Depends(get_session),
):
    position, note_key, note = find_note(exam, topic, slug)
    check_note_access(account, note_key)
    notes = topic_notes(exam, topic)
    following = notes[position + 1] if position + 1 < len(notes) else None
    done = done_keys(session, account)
    exercises = []
    for number, exercise in enumerate(note.exercises, 1):
        key = f"{note_key}/{number}"
        exercises.append(
            {
                "key": key,
                "content": exercise.content,
                "kind": exercise.kind,
                "steps": exercise.steps,
                "trap": exercise.trap,
                "figure": figure_json(exercise.figure),
                "answer": exercise.answer if key in done else None,
                "title": exercise.title,
                "example": block_json(exercise.example),
            }
        )
    return {
        "title": note.title,
        "lead": note.lead,
        "position": position + 1,
        "count": len(notes),
        "next": {"slug": slug_of(following[0]), "title": following[1].title} if following else None,
        "sections": [
            {
                "title": section.title,
                "short": section.short or section.title,
                "warning": section.warning,
                "blocks": [block_json(block) for block in section.blocks],
            }
            for section in note.sections
        ],
        "exercises": exercises,
        "practice": [
            {
                "title": pair.title,
                "example": block_json(pair.example),
                "task": pair.task,
                "items": [item.model_dump() for item in pair.items],
            }
            for pair in note.practice
        ],
    }


class AnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=200)


# Zadanie przykładowe można sprawdzać dowolnie wiele razy; liczy się, czy choć raz było dobrze.
# Odpowiedzi gościa nie są zapisywane.
@router.post("/exercises/{key:path}/check")
def check_exercise(
    key: str,
    body: AnswerIn,
    account: Account | None = Depends(account_or_guest),
    session: Session = Depends(get_session),
):
    _, exercise = find_exercise(key)
    check_note_access(account, key.rsplit("/", 1)[0])
    correct = equivalent(body.answer, exercise.answer, exercise.kind)
    if correct is None:
        raise HTTPException(status_code=422, detail=["Nie da się odczytać wyniku."])
    if account:
        session.add(
            TheoryAnswer(
                account_id=account.id, exercise_key=key, answer=body.answer, correct=correct
            )
        )
        session.commit()
    return {"correct": correct, "answer": exercise.answer if correct else None}


NOTES_INSTRUCTIONS = """Notatki w aplikacji, które uczeń może otworzyć: krótka teoria i zadania do przećwiczenia krok po kroku. Gdy kłopot ucznia bierze się z braków w temacie, o którym jest notatka, np. nie wie, jak dodać ułamki albo w którą stronę przesuwa się wykres, pomóż mu w zadaniu jak zwykle i dodaj jedno zdanie z linkiem do notatki. Link zapisz dokładnie tak jak na liście niżej: [tytuł](notatka:temat/nazwa). To jedyny wyjątek od zakazu Markdownu. Daj najwyżej jeden link w odpowiedzi i nie powtarzaj go w tej samej rozmowie. Przy zwykłej pomyłce w rachunku notatki nie polecaj. Nie wymyślaj notatek spoza listy."""


# Same tytuły i adresy: treść uczeń przeczyta po kliknięciu.
def notes_for_tutor(exam: str, topic: Topic) -> str:
    links = [
        f"[{note.title}](notatka:{code}/{slug_of(key)})"
        for code in exam_topics(exam)
        for key, note in topic_notes(exam, code)
    ]
    own = (
        f"Notatki z tego tematu mają adres zaczynający się od notatka:{topic.code}/."
        if topic_notes(exam, topic.code)
        else "Osobnej notatki z tego tematu nie ma."
    )
    return (
        f"\n\n{NOTES_INSTRUCTIONS}\n" + "\n".join(links) + f"\n\nTemat zadania: {topic.name}. {own}"
    )


# Zadanie dla Konduktora z krokami z notatki jako ściągą i z wynikami, które uczeń już sprawdzał.
def exercise_for_model(note: Note, exercise: Exercise, answers: list[TheoryAnswer]) -> str:
    steps = "\n".join(f"{number}. {step}" for number, step in enumerate(exercise.steps, 1))
    content = exercise.content
    if exercise.figure:
        content += figures_text(figures_json({"content": exercise.figure}))
    text = (
        f"Zadanie przykładowe do notatki „{note.title}”.\n\nTreść zadania:\n{content}"
        f"\n\nRozwiązanie z notatki krok po kroku. To Twoje notatki: sprawdzaj według nich kroki "
        f"ucznia i naprowadzaj, ale nie przepisuj ich uczniowi.\n{steps}"
        f"\n\nPoprawny wynik: {exercise.answer}"
    )
    if answers:
        tried = "; ".join(
            f"{answer.answer} ({'dobrze' if answer.correct else 'źle'})" for answer in answers
        )
        text += f"\n\nWyniki, które uczeń już sprawdzał w aplikacji: {tried}"
    return text


# Próba zadania przykładowego kończy się dobrym wynikiem: wcześniejsze wpisy i obrazy dotyczą
# poprzedniego podejścia.
def attempt_start(session: Session, account: Account, key: str) -> datetime | None:
    return session.scalar(
        select(TheoryAnswer.created_at)
        .where(
            TheoryAnswer.account_id == account.id,
            TheoryAnswer.exercise_key == key,
            TheoryAnswer.correct,
        )
        .order_by(TheoryAnswer.id.desc())
        .limit(1)
    )


@router.post("/exercises/{key:path}/question")
def ask_about_exercise(
    key: str,
    body: QuestionIn,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    note, exercise = find_exercise(key)
    check_ai_budget(session, account)
    if body.messages[-1].role != "user":
        raise HTTPException(status_code=422, detail=["Wpisz pytanie."])
    messages = [message.model_dump() for message in body.messages]
    start = attempt_start(session, account, key)
    since = [TheoryAnswer.created_at > start] if start and not body.checked else []
    answers = session.scalars(
        select(TheoryAnswer)
        .where(TheoryAnswer.account_id == account.id, TheoryAnswer.exercise_key == key, *since)
        .order_by(TheoryAnswer.id.desc())
        .limit(5)
    ).all()
    described = exercise_for_model(note, exercise, list(reversed(answers)))
    attached = decoded_image(body.image)
    image, image_type, previous = attached, body.image_type, None
    earlier = session.scalars(
        select(AiRequest)
        .where(
            AiRequest.account_id == account.id,
            AiRequest.exercise_key == key,
            AiRequest.image.is_not(None),
            *([AiRequest.created_at > start] if start and not body.checked else []),
        )
        .order_by(AiRequest.id.desc())
        .limit(BOARD_VERSIONS - 1)
    ).all()
    if attached is None and earlier:
        image, image_type = earlier[0].image, earlier[0].image_type
        last = messages[-1]
        last["content"] = "(Obraz dołączony wcześniej, bez zmian.)\n" + last["content"]
    elif earlier:
        previous = [(request.image, request.image_type) for request in reversed(earlier)]
    parts = answer_exercise_question(
        described, messages, body.checked, image, image_type, previous, body.strong
    )
    return streamed_answer(
        parts, session, account, None, "pytanie", body.messages[-1].content,
        attached, body.image_type, exercise_key=key,
    )
