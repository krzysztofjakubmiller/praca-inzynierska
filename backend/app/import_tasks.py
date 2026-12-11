import json
import re
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.equivalence import expected_problem, expected_unit
from app.figures import Figure, figure_problems, figure_texts, figures_json
from app.models import Exam, SourceKind, Task, Topic


# Wynik końcowy zadania otwartego, który program porównuje z wpisem ucznia (equivalence.py).
class Result(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Numer zdania albo luki, tylko przy kilku wynikach z osobnymi punktami.
    part: str | None = None
    # Opis pola dla ucznia, tylko przy kilku wynikach bez punktów za części, np. "Objętość".
    label: str | None = None
    expected: str
    kind: Literal[
        "liczba", "wartosci", "przedzial", "punkt", "punkty", "serie", "rownanie", "wyrazenie"
    ]
    points: int | None = Field(default=None, ge=1)
    # Gdy zasady mówią, że brak jednostki albo zła jednostka to błąd rachunkowy (kosztuje punkt).
    unit_required: bool | None = None


# Zasady oceniania zadania otwartego. Pusta lista wyników to dowód. Zasady i uwagi z PDF CKE
# czyta tylko AI, uczeń ich nie widzi.
class Scoring(BaseModel):
    model_config = ConfigDict(extra="forbid")

    results: list[Result]
    rules: str = Field(min_length=1)
    notes: str | None = None


# Przykładowe rozwiązanie z PDF CKE: czyta je tylko model, uczeń nie.
class SolutionMethod(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    content: str = Field(min_length=1)


# Wpis o zadaniu z części PDF CKE o ocenie prac osób ze stwierdzoną dyskalkulią.
class Dyscalculia(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rules: str | None = None
    notes: str | None = None


class TaskIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    year: int
    month: int = Field(ge=1, le=12)
    number: int = Field(ge=1)
    subnumber: int | None = Field(default=None, ge=1)
    max_points: int = Field(ge=1)
    content: str
    has_figure: bool = False
    answer_format: Literal["wielokrotny-wybor", "prawda-falsz", "dobieranie", "dwa-wybory", "otwarte"]
    choices: dict[str, str] | None = None
    # Przy dobieraniu tekst w środku tabeli, np. "i przecinają się w punkcie $P$ o współrzędnych".
    connector: str | None = None
    # Klucz "content" to rysunek pod treścią, etykieta wariantu to rysunek w tym wariancie.
    figures: dict[str, Figure] | None = None
    answer: str | None = None
    scoring: Scoring | None = None
    solutions: list[SolutionMethod] | None = None
    specific_difficulties: str | None = None
    dyscalculia: Dyscalculia | None = None


class TaskFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    exam: str
    topic: str
    read_method: Literal["recznie", "gemini", "inne-ai"]
    read_model: str | None = None
    # Jeden plik to zadania z jednego arkusza, więc formuła jest wspólna.
    formula: Literal[2015, 2023] = 2023
    # Zadania sprawdza osobno TaskIn, żeby błąd w jednym nie ukrywał błędów w pozostałych.
    tasks: list[dict] = Field(min_length=1)


class ImportRejected(Exception):
    def __init__(self, problems: list[str]):
        super().__init__("\n".join(problems))
        self.problems = problems


PYDANTIC_MESSAGES = {
    "missing": "brak pola",
    "extra_forbidden": "nieznane pole",
    "literal_error": "niedozwolona wartość",
    "int_parsing": "to nie jest liczba całkowita",
    "bool_parsing": "to nie jest true ani false",
    "string_type": "to nie jest tekst",
    "greater_than_equal": "za mała wartość",
    "less_than_equal": "za duża wartość",
    "too_short": "za mało elementów",
    "model_type": "to nie jest obiekt {...}",
    "dict_type": "to nie jest obiekt {...}",
    "int_from_float": "to nie jest liczba całkowita",
    "float_parsing": "to nie jest liczba",
    "float_type": "to nie jest liczba",
    "tuple_type": "to nie jest para [x, y]",
    "too_long": "za dużo elementów",
    "greater_than": "za mała wartość",
    "list_type": "to nie jest lista",
    "union_tag_invalid": "nieznany rodzaj rysunku",
    "union_tag_not_found": "brak pola type",
}


def describe(error, place: str) -> str:
    field = ".".join(str(part) for part in error["loc"])
    if field:
        place += f", pole {field}"
    return f"{place}: {PYDANTIC_MESSAGES.get(error['type'], error['msg'])}"


DOLLAR = re.compile(r"(?<!\\)\$")
# \neq i \notin zapisane w JSON-ie z jednym ukośnikiem zamieniają się w nową linię i "eq", "otin".
LOST_NEWLINE_COMMAND = re.compile(r"\n(eq|otin)")


def text_problems(text: str) -> list[str]:
    problems = []
    # W JSON-ie \f, \t, \b i \r to znaki sterujące, więc \frac z jednym ukośnikiem
    # zamienia się po cichu w niewidoczny znak i "rac".
    if any(ord(char) < 32 and char != "\n" for char in text) or LOST_NEWLINE_COMMAND.search(text):
        problems.append("zepsuty LaTeX, pewnie pojedynczy ukośnik (w JSON-ie trzeba pisać \\\\frac)")
    if len(DOLLAR.findall(text)) % 2:
        problems.append("nieparzysta liczba znaków $")
    return problems


def task_problems(task: TaskIn) -> list[str]:
    problems = text_problems(task.content)
    for label, text in (task.choices or {}).items():
        problems += [f"wariant {label}: {problem}" for problem in text_problems(text)]
    if task.answer is not None:
        problems += [f"odpowiedź: {problem}" for problem in text_problems(task.answer)]
    if task.connector is not None:
        problems += [f"connector: {problem}" for problem in text_problems(task.connector)]

    figures = task.figures or {}
    if task.has_figure != bool(figures):
        problems.append("has_figure ma być true wtedy i tylko wtedy, gdy są rysunki (figures)")
    for place, figure in figures.items():
        if place != "content" and place not in (task.choices or {}):
            problems.append(f"rysunek {place}: nie ma takiego wariantu")
        problems += [f"rysunek {place}: {problem}" for problem in figure_problems(figure)]
        for text in figure_texts(figure):
            problems += [f"rysunek {place}: {problem}" for problem in text_problems(text)]

    closed = task.answer_format != "otwarte"
    if closed and not task.choices:
        problems.append("zadanie zamknięte bez wariantów")
    if not closed and task.choices:
        problems.append("zadanie otwarte nie może mieć wariantów")

    # Tabela dobierania ma po lewej warianty z literami, a po prawej z cyframi.
    matching = task.answer_format == "dobieranie"
    if matching and not task.connector:
        problems.append("przy dobieraniu potrzebny jest connector, tekst w środku tabeli")
    if not matching and task.connector is not None:
        problems.append("connector jest tylko przy dobieraniu")
    if matching and task.choices:
        letters = any(label.isalpha() for label in task.choices)
        digits = any(label.isdigit() for label in task.choices)
        if not letters or not digits:
            problems.append("przy dobieraniu potrzebne są warianty z literami i z cyframi")

    # Zadanie z E8: w pierwszym zdaniu wybór A albo B, w drugim C albo D.
    two_choices = task.answer_format == "dwa-wybory"
    if two_choices and task.choices and set(task.choices) != set("ABCD"):
        problems.append("przy dwóch wyborach warianty to A, B dla pierwszego zdania i C, D dla drugiego")

    # Etykiety mają jeden znak (A-F, 1-3), więc każdy znak odpowiedzi to jedna etykieta.
    if closed and task.choices and task.answer is not None:
        if task.answer_format == "prawda-falsz":
            if len(task.answer) != len(task.choices) or set(task.answer) - {"P", "F"}:
                problems.append(f"odpowiedź {task.answer}: przy P/F po jednej literze P albo F na zdanie")
        elif two_choices:
            if len(task.answer) != 2 or task.answer[0] not in "AB" or task.answer[1] not in "CD":
                problems.append(f"odpowiedź {task.answer}: przy dwóch wyborach A albo B, potem C albo D")
        elif set(task.answer) - set(task.choices):
            problems.append(f"odpowiedź {task.answer}: etykieta spoza wariantów")
    if task.scoring is not None:
        problems += scoring_problems(task.scoring, task.answer_format, task.max_points)
    return problems + cke_sections_problems(
        task.solutions, task.specific_difficulties, task.dyscalculia, task.answer_format
    )


def cke_sections_problems(
    solutions: list[SolutionMethod] | None,
    specific_difficulties: str | None,
    dyscalculia: Dyscalculia | None,
    answer_format: str,
) -> list[str]:
    if solutions is None and specific_difficulties is None and dyscalculia is None:
        return []
    if answer_format != "otwarte":
        return ["rozwiązania, specyficzne trudności i dyskalkulia są tylko przy zadaniu otwartym"]
    problems = []
    for solution in solutions or []:
        problems += [f"{solution.name}: {problem}" for problem in text_problems(solution.content)]
    if specific_difficulties is not None:
        problems += [
            f"specyficzne trudności: {problem}" for problem in text_problems(specific_difficulties)
        ]
    if dyscalculia is not None:
        if not dyscalculia.rules and not dyscalculia.notes:
            problems.append("dyskalkulia: pusty wpis, usuń pole dyscalculia")
        for text in (dyscalculia.rules or "", dyscalculia.notes or ""):
            problems += [f"dyskalkulia: {problem}" for problem in text_problems(text)]
    return problems


def scoring_problems(scoring: Scoring, answer_format: str, max_points: int) -> list[str]:
    if answer_format != "otwarte":
        return ["zasady oceniania (scoring) są tylko przy zadaniu otwartym"]
    problems = text_problems(scoring.rules) + text_problems(scoring.notes or "")
    for number, result in enumerate(scoring.results, start=1):
        place = f"wynik {number}"
        problems += [f"{place}: {problem}" for problem in text_problems(result.expected)]
        # Wzorzec, którego nie da się odczytać, wywróciłby sprawdzanie dopiero u ucznia.
        problem = expected_problem(result.expected, result.kind)
        if problem:
            problems.append(f"{place}: {problem}")
        if result.unit_required and (result.kind != "liczba" or not expected_unit(result.expected)):
            problems.append(f"{place}: unit_required tylko przy liczbie z jednostką, np. 28 cm^2")

    # Części z własnymi punktami (np. dwa zdania w 12.1) albo jedna odpowiedź za komplet.
    with_part = [result for result in scoring.results if result.part is not None]
    with_points = [result for result in scoring.results if result.points is not None]
    with_label = [result for result in scoring.results if result.label is not None]
    if any("$" in result.label for result in with_label):
        problems.append("label to zwykły tekst, bez $")
    several_without_part = not with_part and len(scoring.results) > 1
    if several_without_part and len(with_label) != len(scoring.results):
        problems.append("przy kilku wynikach bez part każdy potrzebuje label")
    if with_label and not several_without_part:
        problems.append("label jest tylko przy kilku wynikach bez part")
    if not with_part:
        if with_points:
            problems.append("points jest tylko przy wynikach z part")
    elif len(with_part) != len(scoring.results) or len(with_part) == 1:
        problems.append("part jest przy wszystkich wynikach albo przy żadnym, i tylko przy kilku")
    elif len(with_points) != len(with_part):
        problems.append("przy wynikach z part każdy potrzebuje points")
    elif sum(result.points for result in with_points) != max_points:
        total = sum(result.points for result in with_points)
        problems.append(f"części dają razem {total} pkt, a zadanie ma {max_points}")
    return problems


def scoring_json(scoring: Scoring | None) -> dict | None:
    if scoring is None:
        return None
    return scoring.model_dump(exclude_none=True)


def solutions_json(solutions: list[SolutionMethod] | None) -> list[dict] | None:
    if not solutions:
        return None
    return [solution.model_dump() for solution in solutions]


def dyscalculia_json(dyscalculia: Dyscalculia | None) -> dict | None:
    if dyscalculia is None:
        return None
    return dyscalculia.model_dump(exclude_none=True)


def task_label(index: int, task: TaskIn) -> str:
    number = f"{task.number}.{task.subnumber}" if task.subnumber else str(task.number)
    return f"zadanie {index} ({task.source} {task.year}, nr {number})"


def parse_json(text: str):
    text = text.strip()
    # Gemini mimo instrukcji często owija odpowiedź w blok ```json ... ```.
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].removesuffix("```")
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise ImportRejected(
            [
                f"niepoprawny JSON (wiersz {error.lineno}, kolumna {error.colno}): {error.msg}; "
                "najczęstsza przyczyna to pojedynczy ukośnik w LaTeX-u"
            ]
        ) from None


# Zapisuje cały plik albo nic: przy jakimkolwiek błędzie rzuca ImportRejected ze wszystkimi
# problemami naraz. Zwraca id nowych zadań. Zatwierdzenie transakcji należy do wywołującego.
def import_tasks(session: Session, data) -> list[int]:
    try:
        file = TaskFile.model_validate(data)
    except ValidationError as error:
        raise ImportRejected([describe(problem, "plik") for problem in error.errors()]) from None

    exam = session.scalar(select(Exam).where(Exam.code == file.exam))
    if exam is None:
        raise ImportRejected([f"nieznany egzamin {file.exam}"])

    problems = []
    topic = session.scalar(
        select(Topic).where(Topic.exam_id == exam.id, Topic.code == file.topic)
    )
    if topic is None:
        problems.append(f"nieznany temat {file.topic} w egzaminie {file.exam}")
    kinds = {
        kind.code: kind
        for kind in session.scalars(
            select(SourceKind).where(SourceKind.exam_id == exam.id).order_by(SourceKind.id)
        )
    }

    seen = set()
    tasks = []
    for index, raw in enumerate(file.tasks, start=1):
        try:
            task = TaskIn.model_validate(raw)
        except ValidationError as error:
            problems += [describe(problem, f"zadanie {index}") for problem in error.errors()]
            continue
        tasks.append(task)

        label = task_label(index, task)
        problems += [f"{label}: {problem}" for problem in task_problems(task)]

        kind = kinds.get(task.source)
        if kind is None:
            problems.append(f"{label}: nieznane źródło, dostępne: {', '.join(kinds)}")
            continue
        key = (kind.id, task.year, task.month, task.number, task.subnumber)
        if key in seen:
            problems.append(f"{label}: powtórzone w pliku")
        seen.add(key)
        existing = session.scalar(
            select(Task.id).where(
                Task.source_kind_id == kind.id,
                Task.year == task.year,
                Task.month == task.month,
                Task.formula == file.formula,
                Task.number == task.number,
                Task.subnumber.is_not_distinct_from(task.subnumber),
            )
        )
        if existing is not None:
            problems.append(f"{label}: już jest w bazie (id {existing})")

    if problems:
        raise ImportRejected(problems)

    saved = []
    for task in tasks:
        saved.append(
            Task(
                exam_id=exam.id,
                topic_id=topic.id,
                source_kind_id=kinds[task.source].id,
                year=task.year,
                month=task.month,
                formula=file.formula,
                number=task.number,
                subnumber=task.subnumber,
                max_points=task.max_points,
                content=task.content,
                has_figure=task.has_figure,
                answer_format=task.answer_format,
                choices=task.choices,
                connector=task.connector,
                figures=figures_json(task.figures),
                answer=task.answer,
                scoring=scoring_json(task.scoring),
                solutions=solutions_json(task.solutions),
                specific_difficulties=task.specific_difficulties,
                dyscalculia=dyscalculia_json(task.dyscalculia),
                read_method=file.read_method,
                read_model=file.read_model,
                ai_content=task.content if file.read_method != "recznie" else None,
            )
        )
    session.add_all(saved)
    session.flush()
    return [task.id for task in saved]


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Użycie: python -m app.import_tasks plik.json")
    text = Path(sys.argv[1]).read_text(encoding="utf-8")

    with SessionLocal() as session:
        try:
            ids = import_tasks(session, parse_json(text))
        except ImportRejected as rejected:
            print("Plik odrzucony, nic nie zapisano:")
            for problem in rejected.problems:
                print(f"- {problem}")
            sys.exit(1)
        session.commit()
    print(f"Zapisano zadań: {len(ids)}")


if __name__ == "__main__":
    main()
