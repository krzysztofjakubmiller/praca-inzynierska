import json
import math
import random
import re
from functools import lru_cache
from itertools import combinations
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    TypeAdapter,
    ValidationError,
    model_validator,
)
from sqlalchemy.orm import Session
from sympy import (
    Abs,
    Function,
    Integer,
    Mod,
    Pow,
    Rational,
    S,
    Symbol,
    igcd,
    latex,
    nan,
    pi,
    root,
    sqrt,
    zoo,
)

from app.equivalence import (
    KINDS,
    MAX_EXPONENT,
    METHOD_DOT,
    Unreadable,
    decimal_latex,
    equivalent,
    expected_problem,
    parse_unevaluated,
    read,
    same_number,
)
from app.figures import Figure, Number, figure_problems, figures_json
from app.import_tasks import Scoring, describe, scoring_json, text_problems
from app.models import Task, TaskTemplate

Name = Annotated[str, StringConstraints(pattern=r"^[A-Za-z][A-Za-z0-9]*$")]


# gcd z SymPy dla symboli od razu zwraca 1, zanim podstawi się liczby. Ten liczy dopiero
# dla liczb całkowitych, np. w warunku "gcd(a, b) == 1".
class Gcd(Function):
    @classmethod
    def eval(cls, first, second):
        if first.is_Integer and second.is_Integer:
            return Integer(igcd(first, second))
        return None


# Funkcje, których wolno używać w wyrażeniach szablonu. Każda inna nazwa to błąd.
FUNCTIONS = {"sqrt": sqrt, "root": root, "Mod": Mod, "gcd": Gcd, "Abs": Abs, "pi": pi}
# Jak przy wpisie ucznia: parse_expr używa eval, a szablon pisze AI.
TEMPLATE_TEXT = re.compile(r"[0-9A-Za-z+\-*/^().,<>=!\s]+")
# Podwójne nawiasy, bo pojedyncze klamry są w każdym \frac. Bez "[" zaraz po "[[", żeby
# \sqrt[[[k]]]{a} dało stopień pierwiastka k, a nie wyrażenie "[k".
PLACEHOLDER = re.compile(r"\[\[(?!\[)(.+?)\]\]")

# W prawda/fałsz klucz może zależeć od wylosowanych danych.
SUPPORTED_FORMATS = ("wielokrotny-wybor", "prawda-falsz", "dwa-wybory", "dobieranie", "otwarte")
MAX_OPTIONS = 1000
# Tyle prób losowania dla ucznia, zanim zostanie oryginał.
MAX_DRAWS = 1000
CHECK_DRAWS = 200
MIN_VARIANTS = 5

FIGURES = TypeAdapter(dict[str, Figure])


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Param(Strict):
    # Przedział od from do to co step albo lista one_of.
    from_: Number | None = Field(default=None, alias="from")
    to: Number | None = None
    step: Number = Field(default=1, gt=0)
    one_of: list[Number] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def one_form(self):
        has_range = self.from_ is not None and self.to is not None
        if has_range == (self.one_of is not None):
            raise ValueError("parametr ma mieć from i to albo one_of")
        if has_range and not 1 <= len(self.options()) <= MAX_OPTIONS:
            raise ValueError(f"parametr ma mieć od 1 do {MAX_OPTIONS} wartości")
        return self

    def options(self) -> list[Rational]:
        if self.one_of is not None:
            return [Rational(str(value)) for value in self.one_of]
        low, high, step = (Rational(str(value)) for value in (self.from_, self.to, self.step))
        if high < low:
            return []
        return [low + index * step for index in range(int((high - low) / step) + 1)]


# Fragment tekstu, który zależy od wylosowanej liczby, a nie da się go policzyć, np. suma
# b składników: dla b = 3 „3^{[[n]]} + 3^{[[n]]} + 3^{[[n]]}”. Wstawiany jako [[nazwa]].
class TextByParam(Strict):
    by: Name
    # Tekst dla każdej wartości parametru by, kluczem jest wartość zapisana jak w original.
    values: dict[str, str]


class Template(Strict):
    params: dict[Name, Param] = Field(min_length=1)
    # Wartości liczone z parametrów, w kolejności zapisu.
    computed: dict[Name, str] = {}
    texts: dict[Name, TextByParam] = {}
    # Wyrażenia, które po podstawieniu liczb muszą być prawdą, np. "k != b".
    conditions: list[str] = []
    content: str
    choices: dict[str, str] | None = None
    # Jak figures przy zadaniu, ale w miejscu liczby może stać "[[wyrażenie]]".
    figures: dict[str, dict] | None = None
    answer: str
    # Jak scoring przy zadaniu otwartym; [[...]] w wynikach, zasadach i uwagach, bo AI ocenia
    # rozwiązanie według zasad i przy wariancie potrzebuje w nich liczb wariantu.
    scoring: dict | None = None
    # Liczby z oryginału. Szablon z nimi musi dać dokładnie zadanie z arkusza.
    original: dict[Name, Number | str]

    @model_validator(mode="after")
    def known_names(self):
        taken = set(self.params) & set(self.computed)
        if taken:
            raise ValueError(f"nazwa {', '.join(sorted(taken))} jest i w params, i w computed")
        reserved = (set(self.params) | set(self.computed)) & set(FUNCTIONS)
        if reserved:
            raise ValueError(f"nazwa {', '.join(sorted(reserved))} jest zajęta przez funkcję")
        if set(self.original) != set(self.params):
            raise ValueError("original ma mieć wartość każdego parametru i nic więcej")
        for name, text in self.texts.items():
            if name in self.params or name in self.computed or name in FUNCTIONS:
                raise ValueError(f"nazwa tekstu {name} jest już zajęta")
            if text.by not in self.params:
                raise ValueError(f"tekst {name} zależy od {text.by}, a to nie jest parametr")
            needed = {str(to_json(value)) for value in self.params[text.by].options()}
            missing = ", ".join(sorted(needed - set(text.values)))
            if missing:
                raise ValueError(f"tekst {name} nie ma wersji dla {text.by} = {missing}")
        return self


def to_json(value: Rational) -> int | str:
    return int(value) if value.q == 1 else str(value)


@lru_cache(maxsize=4096)
def parsed(expression: str, names: frozenset):
    # Wyrażenie parsuje się raz, a przy każdym losowaniu tylko podstawia liczby. Parsowanie
    # jest wielokrotnie wolniejsze od liczenia, a sprawdzenie szablonu to setki losowań.
    if len(expression) > 300 or not TEMPLATE_TEXT.fullmatch(expression):
        raise Unreadable(f"niedozwolone znaki w wyrażeniu {expression}")
    if METHOD_DOT.search(expression):
        raise Unreadable(f"kropka poza ułamkiem dziesiętnym w wyrażeniu {expression}")
    unknown = set(re.findall(r"[A-Za-z][A-Za-z0-9]*", expression)) - names - set(FUNCTIONS)
    if unknown:
        raise Unreadable(f"nieznana nazwa {', '.join(sorted(unknown))} w wyrażeniu {expression}")
    symbols = {name: Symbol(name) for name in names}
    try:
        return parse_unevaluated(expression.replace("^", "**"), FUNCTIONS | symbols)
    except Unreadable as error:
        raise Unreadable(f"nie da się odczytać wyrażenia {expression}") from error


def substitute(expr, values: dict):
    # Od liści w górę, żeby wykładnik był znany, zanim potęga się policzy: 9^(9^9) odpada
    # na sprawdzeniu, a nie po godzinie liczenia.
    if expr.is_Symbol:
        return values[expr.name]
    if not expr.args:
        return expr
    args = [substitute(arg, values) for arg in expr.args]
    if isinstance(expr, Pow) and args[1].is_number and abs(complex(args[1])) > MAX_EXPONENT:
        raise Unreadable
    return expr.func(*args)


def evaluate(expression: str, values: dict):
    expr = parsed(expression, frozenset(values))
    try:
        value = substitute(expr, values)
    # Liczby z losowania mogą dać np. pierwiastek z ujemnej, a SymPy rzuca wtedy różne wyjątki.
    except Exception as error:
        raise Unreadable(f"nie da się policzyć wyrażenia {expression}") from error
    if value.has(zoo, nan):
        raise Unreadable(f"dzielenie przez zero w wyrażeniu {expression}")
    return value


def thousands_latex(value) -> str:
    # Jak w arkuszach CKE: 1300 bez odstępu, od 10 000 odstęp co trzy cyfry, 10\,400.
    if not value.is_Integer:
        raise Unreadable(f"{value} nie jest liczbą całkowitą")
    digits = str(abs(int(value)))
    if len(digits) > 4:
        groups = [digits[max(end - 3, 0) : end] for end in range(len(digits), 0, -3)]
        digits = "\\,".join(reversed(groups))
    return ("-" if value < 0 else "") + digits


# Liczebnik w formie z „dwa razy”, bo tak CKE pisze krotności w treści zadań.
WORDS = {
    2: "dwa", 3: "trzy", 4: "cztery", 5: "pięć", 6: "sześć", 7: "siedem", 8: "osiem", 9: "dziewięć"
}


def show(placeholder: str, values: dict) -> str:
    # [[x]] to liczba w LaTeX-u (\frac{6}{5}), [[x | dziesietnie]] to 1{,}2,
    # [[x | tysiace]] to 10\,400, [[x | slownie]] to „trzy”.
    expression, _, style = placeholder.partition("|")
    value = evaluate(expression, values)
    if style.strip() == "dziesietnie":
        return decimal_latex(value)
    if style.strip() == "tysiace":
        return thousands_latex(value)
    if style.strip() == "slownie":
        if value not in WORDS:
            raise Unreadable(f"{value} nie ma zapisu słownego, tylko liczby od 2 do 9")
        return WORDS[int(value)]
    if style.strip():
        raise Unreadable(f"nieznany format {style.strip()}")
    return latex(value)


def fill(text: str, values: dict) -> str:
    return PLACEHOLDER.sub(lambda match: show(match.group(1), values), text)


def fill_json(data, values: dict):
    if isinstance(data, dict):
        return {key: fill_json(value, values) for key, value in data.items()}
    if isinstance(data, list):
        return [fill_json(value, values) for value in data]
    if not isinstance(data, str):
        return data
    whole = PLACEHOLDER.fullmatch(data)
    if not whole:
        return fill(data, values)
    # Cały napis "[[a]]" w rysunku to liczba, np. współrzędna punktu.
    value = evaluate(whole.group(1), values)
    if not value.is_real:
        raise Unreadable(f"{data} w rysunku nie jest liczbą")
    return int(value) if value.is_integer else float(value)


# Kolejność kluczy w computed nie musi być kolejnością liczenia: JSONB w Postgresie zapisuje
# krótsze klucze najpierw, więc o = d2 + d3 może przyjść przed d2. Wartość liczy się, gdy
# wszystkie nazwy, których używa, są już policzone.
def all_values(template: Template, params: dict) -> dict:
    values = {name: Rational(str(value)) for name, value in params.items()}
    waiting = dict(template.computed)
    while waiting:
        ready = [
            name
            for name, expression in waiting.items()
            if not set(re.findall(r"[A-Za-z][A-Za-z0-9]*", expression)) & set(waiting)
        ]
        if not ready:
            raise Unreadable(f"computed {', '.join(sorted(waiting))} zależą od siebie nawzajem")
        for name in ready:
            values[name] = evaluate(waiting.pop(name), values)
    return values


def conditions_hold(template: Template, values: dict) -> bool:
    for condition in template.conditions:
        result = evaluate(condition, values)
        if result not in (S.true, S.false):
            raise Unreadable(f"warunek {condition} nie daje prawdy ani fałszu")
        if result == S.false:
            return False
    return True


def with_texts(template: Template, values: dict, data):
    if isinstance(data, dict):
        return {key: with_texts(template, values, value) for key, value in data.items()}
    if isinstance(data, list):
        return [with_texts(template, values, value) for value in data]
    if not isinstance(data, str):
        return data
    for name, choice in template.texts.items():
        data = data.replace(f"[[{name}]]", choice.values[str(to_json(values[choice.by]))])
    return data


def render(template: Template, params: dict) -> dict:
    values = all_values(template, params)

    def filled(text: str) -> str:
        return fill(with_texts(template, values, text), values)

    rendered = {
        "content": filled(template.content),
        "choices": None,
        "figures": None,
        "answer": filled(template.answer),
        "scoring": None,
    }
    if template.choices is not None:
        rendered["choices"] = {label: filled(text) for label, text in template.choices.items()}
    if template.figures is not None:
        try:
            figures = FIGURES.validate_python(fill_json(template.figures, values))
        except ValidationError as error:
            raise Unreadable(describe(error.errors()[0], "rysunek")) from error
        rendered["figures"] = figures_json(figures)
    if template.scoring is not None:
        try:
            scoring = Scoring.model_validate(
                fill_json(with_texts(template, values, template.scoring), values)
            )
        except ValidationError as error:
            raise Unreadable(describe(error.errors()[0], "zasady oceniania")) from error
        rendered["scoring"] = scoring_json(scoring)
    return rendered


def draw_params(template: Template, rng: random.Random) -> dict:
    return {name: to_json(rng.choice(param.options())) for name, param in template.params.items()}


def rendered_texts(rendered: dict) -> list[str]:
    texts = [rendered["content"], rendered["answer"], *(rendered["choices"] or {}).values()]
    scoring = rendered["scoring"]
    if scoring:
        texts += [scoring["rules"], scoring.get("notes") or ""]
        texts += [result["expected"] for result in scoring["results"]]
    return texts


# Takie losowanie generator po cichu odrzuca i losuje dalej; to nie jest błąd szablonu.
# Równe są też odpowiedzi zapisane inaczej, np. 4^{6} i 2^{12}: pytanie miałoby dwie dobre.
def has_equal_choices(rendered: dict, answer_format: str = "") -> bool:
    # Gdy odpowiedzią jest rysunek, tekst odpowiedzi jest pusty i różnią się same rysunki.
    figures = rendered.get("figures") or {}
    choices = rendered["choices"] or {}
    answer = rendered.get("answer") or ""

    def same_question(first_label: str, second_label: str) -> bool:
        # Przy dwóch wyborach A/B i C/D, a przy dobieraniu litery i cyfry to osobne pytania.
        if answer_format == "dwa-wybory":
            return (first_label in "AB") == (second_label in "AB")
        if answer_format == "dobieranie":
            return first_label.isdigit() == second_label.isdigit()
        return True

    written = {
        label: normalized(text) + json.dumps(figures.get(label), sort_keys=True)
        for label, text in choices.items()
    }
    if any(written[a] == written[b] and same_question(a, b) for a, b in combinations(choices, 2)):
        return True

    def clash(first_label: str, second_label: str) -> bool:
        if answer_format in ("dwa-wybory", "dobieranie"):
            return same_question(first_label, second_label)
        # Przy dwóch dobrych odpowiedziach CKE daje celowo dwa zapisy tego samego wzoru
        # (dobre albo złe, np. -(x-3)^2 i -x^2+6x-9); zła jest tylko dobra równa złej.
        if len(answer) > 1:
            return (first_label in answer) != (second_label in answer)
        return True

    values = []
    for label, text in choices.items():
        try:
            values.append((label, read(text, "wyrazenie")))
        except Unreadable:
            continue
    return any(
        clash(first_label, second_label) and same_number(first, second)
        for (first_label, first), (second_label, second) in combinations(values, 2)
    )


def variant_problems(rendered: dict, answer_format: str = "") -> list[str]:
    problems = []
    if answer_format == "dwa-wybory":
        if set(rendered["choices"] or {}) != set("ABCD"):
            problems.append("przy dwóch wyborach potrzebne są odpowiedzi A, B, C i D")
        answer = rendered["answer"]
        if len(answer) != 2 or answer[0] not in "AB" or answer[1] not in "CD":
            problems.append("przy dwóch wyborach klucz to A albo B, potem C albo D")
    if answer_format == "dobieranie":
        answer = rendered["answer"]
        known = set(answer) <= set(rendered["choices"] or {})
        if not (known and len(answer) == 2 and answer[0].isalpha() and answer[1].isdigit()):
            problems.append("przy dobieraniu klucz to litera i cyfra z odpowiedzi do wyboru")
    for text in rendered_texts(rendered):
        problems += text_problems(text)
    for place, figure in FIGURES.validate_python(rendered["figures"] or {}).items():
        problems += [f"rysunek {place}: {problem}" for problem in figure_problems(figure)]
    results = rendered["scoring"]["results"] if rendered["scoring"] else []
    for number, result in enumerate(results, start=1):
        problem = expected_problem(result["expected"], result["kind"])
        if problem:
            problems.append(f"wynik {number}: {problem}")
    return problems


# Wariant, który uczeń zobaczy dokładnie jak oryginał, nie jest wariantem: w powtórce byłby
# tym samym zadaniem z napisem „wariant”, a w podglądzie nic by nie pokazał.
def seen_by_student(rendered: dict) -> str:
    return json.dumps([rendered["content"], rendered["figures"], rendered["choices"]], sort_keys=True)


def draw_values(template: Template, seed: int, answer_format: str = "") -> dict | None:
    rng = random.Random(seed)
    original = seen_by_student(render(template, template.original))
    for _ in range(MAX_DRAWS):
        params = draw_params(template, rng)
        try:
            if not conditions_hold(template, all_values(template, params)):
                continue
            rendered = render(template, params)
        except Unreadable:
            continue
        if seen_by_student(rendered) == original:
            continue
        if not has_equal_choices(rendered, answer_format) and not variant_problems(rendered, answer_format):
            return params
    return None


def normalized(text: str) -> str:
    # Szablon musi pisać 2^{[[n]]}, bo n bywa dwucyfrowe, a arkusz pisze 2^8. W LaTeX-u to
    # to samo, podobnie jak odstępy.
    return re.sub(r"([\^_])\{(\w)\}", r"\1\2", re.sub(r"\s+", "", text))


def same_text(first: str, second: str) -> bool:
    return normalized(first) == normalized(second)


def difference(rendered: str, original: str) -> str:
    rendered, original = normalized(rendered), normalized(original)
    start = next(
        (index for index, (a, b) in enumerate(zip(rendered, original)) if a != b),
        min(len(rendered), len(original)),
    )
    begin = max(start - 15, 0)
    return f"„{rendered[begin : start + 25]}” zamiast „{original[begin : start + 25]}”"


def same_result(rendered: str, original: str, kind: str | None) -> bool:
    if same_text(rendered, original):
        return True
    if kind is None:
        return False
    try:
        return equivalent(rendered, original, kind) is True
    except ValueError:
        return False


def original_problems(task: Task, template: Template) -> list[str]:
    try:
        rendered = render(template, template.original)
    except Unreadable as error:
        return [f"oryginał: {error}"]
    problems = []
    if not same_text(rendered["content"], task.content):
        problems.append(f"treść dla liczb z oryginału: {difference(rendered['content'], task.content)}")
    if (rendered["choices"] is None) != (task.choices is None):
        problems.append("odpowiedzi do wyboru są tylko w szablonie albo tylko w zadaniu")
    elif task.choices is not None:
        if set(rendered["choices"]) != set(task.choices):
            problems.append("inne etykiety odpowiedzi niż w zadaniu")
        for label in sorted(set(rendered["choices"]) & set(task.choices)):
            if not same_text(rendered["choices"][label], task.choices[label]):
                text = difference(rendered["choices"][label], task.choices[label])
                problems.append(f"odpowiedź {label} dla liczb z oryginału: {text}")
    if rendered["figures"] != task.figures:
        problems.append("rysunek dla liczb z oryginału różni się od rysunku zadania")
    if task.answer_format == "otwarte":
        # Wynik otwartego wystarczy równoważny: szablon da \frac{6}{5}, a w kluczu jest 1{,}2.
        answer = task.answer or ""
        if not any(same_result(rendered["answer"], answer, kind) for kind in (None, *KINDS)):
            problems.append(f"wynik dla liczb z oryginału: {difference(rendered['answer'], answer)}")
    elif rendered["answer"] != task.answer:
        problems.append(f"klucz {rendered['answer']} zamiast {task.answer}")
    problems += original_scoring_problems(rendered["scoring"], task.scoring)
    return problems


def original_scoring_problems(rendered: dict | None, original: dict | None) -> list[str]:
    if (rendered is None) != (original is None):
        return ["zasady oceniania są tylko w szablonie albo tylko w zadaniu"]
    if rendered is None:
        return []
    problems = []
    for field in ("rules", "notes"):
        text, task_text = rendered.get(field) or "", original.get(field) or ""
        if not same_text(text, task_text):
            problems.append(f"zasady oceniania, pole {field}: {difference(text, task_text)}")
    results, task_results = rendered["results"], original["results"]
    if len(results) != len(task_results):
        problems.append(f"szablon ma {len(results)} wyników, a zadanie {len(task_results)}")
        return problems
    for number, (result, task_result) in enumerate(zip(results, task_results), start=1):
        for field in ("part", "kind", "points"):
            if result.get(field) != task_result.get(field):
                problems.append(f"wynik {number}: inne pole {field} niż w zadaniu")
        expected, task_expected = result["expected"], task_result["expected"]
        if not same_result(expected, task_expected, task_result["kind"]):
            problems.append(f"wynik {number}: {difference(expected, task_expected)}")
    return problems


def check_template(task: Task, data) -> dict:
    result = {"passed": False, "problems": [], "draws": CHECK_DRAWS, "successful": 0, "distinct": 0}
    try:
        template = Template.model_validate(data)
    except ValidationError as error:
        result["problems"] = [describe(problem, "szablon") for problem in error.errors()]
        return result
    if task.answer_format not in SUPPORTED_FORMATS:
        result["problems"] = [f"zadania w formacie {task.answer_format} nie mają jeszcze szablonów"]
        return result

    problems = original_problems(task, template)
    # [[a]]2 przy a = 1 daje 12 jak w oryginale, a przy a = 4 daje 42 zamiast przeliczonej liczby.
    glued = re.search(r"\[\[[^\[\]]+\]\]\d", json.dumps(data, ensure_ascii=False))
    if glued:
        problems.append(f"cyfra dopisana do parametru: {glued[0]}")
    try:
        original = seen_by_student(render(template, template.original))
    except Unreadable:
        original = None
    seen = set()
    for seed in range(CHECK_DRAWS):
        params = draw_params(template, random.Random(seed))
        try:
            if not conditions_hold(template, all_values(template, params)):
                continue
            rendered = render(template, params)
        except Unreadable as error:
            found = [str(error)]
        else:
            if has_equal_choices(rendered, task.answer_format):
                continue
            result["successful"] += 1
            found = variant_problems(rendered, task.answer_format)
            # Różne warianty to różne dane w treści albo na rysunku (np. proste na wykresie przy
            # stałej treści); ten sam wynik przy innych danych jest dobry. Przy prawda/fałsz
            # dane są też w samych stwierdzeniach.
            data = [rendered["content"], rendered["figures"]]
            if task.answer_format == "prawda-falsz":
                data.append(rendered["choices"])
            if not found and seen_by_student(rendered) != original:
                seen.add(json.dumps(data, sort_keys=True))
        for problem in found:
            # Ten sam błąd w wielu losowaniach to jeden problem, z przykładem liczb.
            if not any(known.startswith(problem) for known in problems):
                problems.append(f"{problem} (np. dla {json.dumps(params)})")
    result["distinct"] = len(seen)
    if result["successful"] == 0:
        problems.append("żadne losowanie nie daje poprawnego wariantu")
    elif result["distinct"] < MIN_VARIANTS:
        problems.append(
            f"warianty z różnymi danymi: {result['distinct']}, potrzeba co najmniej {MIN_VARIANTS}"
        )
    result["problems"] = problems
    result["passed"] = not problems
    return result


def checked_template(session: Session, task: Task) -> Template | None:
    row = session.get(TaskTemplate, task.id)
    if row is None or row.review_status != "sprawdzone":
        return None
    return Template.model_validate(row.body)


def pick_variant(session: Session, task: Task, seed: int) -> dict | None:
    template = checked_template(session, task)
    return draw_values(template, seed, task.answer_format) if template else None


# Wersja zadania do powtórki: None to oryginał, liczby to wariant. Oryginał i każdy wariant mają
# taką samą szansę, ale najpierw przychodzą te, których uczeń nie robił (done: liczby z jego
# rozwiązań, None przy oryginale). Po zrobieniu wszystkich losuje znowu z całości.
# Układy liczb idą w losowej kolejności bez powtórzeń, bo wypisanie wszystkich trwałoby przy
# niektórych zadaniach kilka sekund.
def pick_version(
    session: Session, task: Task, seed: int, done: list[dict | None]
) -> dict | None:
    template = checked_template(session, task)
    if template is None:
        return None
    options = {name: param.options() for name, param in template.params.items()}
    count = math.prod(len(values) for values in options.values())
    original = seen_by_student(render(template, template.original))
    # Porównanie po wyglądzie, bo różne liczby dają czasem tę samą treść.
    done_texts = {
        seen_by_student(render(template, variant))
        for variant in done
        if variant is not None and is_variant(template, variant)
    }
    if None in done:
        done_texts.add(original)
    repeated = []
    # Numer o jeden większy od ostatniego układu oznacza oryginał.
    order = random.Random(seed).sample(range(count + 1), min(count + 1, MAX_DRAWS))
    for index in order:
        if index == count:
            params, text = None, original
        else:
            params = {}
            for name, values in options.items():
                index, position = divmod(index, len(values))
                params[name] = to_json(values[position])
            try:
                if not conditions_hold(template, all_values(template, params)):
                    continue
                rendered = render(template, params)
            except Unreadable:
                continue
            text = seen_by_student(rendered)
            if text == original or has_equal_choices(rendered, task.answer_format):
                continue
            if variant_problems(rendered, task.answer_format):
                continue
        if text not in done_texts:
            return params
        repeated.append(params)
    return repeated[0] if repeated else None


def is_variant(template: Template, variant: dict) -> bool:
    # Liczby wariantu wracają z przeglądarki przy sprawdzaniu odpowiedzi, więc muszą być
    # z przedziałów szablonu i spełniać warunki, inaczej uczeń mógłby podesłać własne.
    if set(variant) != set(template.params):
        return False
    try:
        params = {name: Rational(str(value)) for name, value in variant.items()}
        if any(params[name] not in param.options() for name, param in template.params.items()):
            return False
        return conditions_hold(template, all_values(template, variant))
    except (Unreadable, TypeError, ValueError):
        return False


def shuffled(rendered: dict, variant: dict) -> dict:
    # Kolejność A–D wynika z liczb wariantu: ten sam wariant ma zawsze tę samą kolejność, więc
    # przy rozwiązaniu wystarczy zapisać liczby. Tylko gdy klucz to jedna etykieta.
    choices = rendered["choices"]
    if choices is None or rendered["answer"] not in choices:
        return rendered
    labels = list(choices)
    order = labels[:]
    random.Random(json.dumps(variant, sort_keys=True)).shuffle(order)
    new_label = dict(zip(order, labels))
    # Rysunek w odpowiedzi idzie razem z nią; rysunek pod treścią ("content") zostaje.
    figures = rendered["figures"]
    if figures:
        figures = {new_label.get(place, place): figure for place, figure in figures.items()}
    return rendered | {
        # Etykiety zostają po kolei A, B, C, D, zmienia się tylko to, co pod nimi.
        "choices": {label: choices[old] for label, old in zip(labels, order)},
        "answer": new_label[rendered["answer"]],
        "figures": figures,
    }


def variant_of(session: Session, task: Task, variant: dict) -> dict:
    template = checked_template(session, task)
    if template is None or not is_variant(template, variant):
        raise ValueError(f"zadanie {task.id} nie ma takiego wariantu")
    return shuffled(render(template, variant), variant)


# Zadanie tak, jak widział je uczeń: kopia z liczbami wariantu, która nie trafia do sesji bazy,
# więc nic się nie zapisze. Klucz, opis dla AI i punkty liczą się z niej tymi samymi funkcjami
# co dla oryginału.
def task_with_variant(session: Session, task: Task, variant: dict) -> Task:
    rendered = variant_of(session, task, variant)
    copy = Task(**{column.key: getattr(task, column.key) for column in Task.__table__.columns})
    copy.content = rendered["content"]
    copy.choices = rendered["choices"]
    copy.figures = rendered["figures"]
    copy.answer = rendered["answer"]
    # Program sprawdza wpis ucznia z wynikami ze scoring, więc też muszą być z liczb wariantu.
    copy.scoring = rendered["scoring"]
    return copy
