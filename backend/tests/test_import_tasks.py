import json

import pytest
from sqlalchemy import func, select

from app.import_tasks import ImportRejected, import_tasks, parse_json
from app.models import Task


def task(**changes):
    fields = {
        "source": "maj",
        "year": 2024,
        "month": 5,
        "number": 3,
        "max_points": 1,
        "content": "Liczba $\\log_2 8$ jest równa",
        "answer_format": "wielokrotny-wybor",
        "choices": {"A": "$1$", "B": "$2$", "C": "$3$", "D": "$4$"},
        "answer": "C",
    }
    fields.update(changes)
    return fields


def task_file(*tasks, **changes):
    data = {
        "exam": "matura-podstawowa",
        "topic": "logarytmy",
        "read_method": "gemini",
        "read_model": "gemini-2.5-pro",
        "tasks": list(tasks) or [task()],
    }
    data.update(changes)
    return data


def rejected(session, data):
    with pytest.raises(ImportRejected) as error:
        import_tasks(session, data)
    return error.value.problems


def task_count(session):
    return session.scalar(select(func.count()).select_from(Task))


def test_tasks_are_saved_for_review(session):
    ids = import_tasks(session, task_file(task(), task(number=4, answer=None)))

    saved = session.scalars(select(Task).order_by(Task.number)).all()
    assert ids == [task.id for task in saved]
    assert [task.review_status for task in saved] == ["do-sprawdzenia", "do-sprawdzenia"]
    assert saved[0].choices == {"A": "$1$", "B": "$2$", "C": "$3$", "D": "$4$"}
    assert saved[0].ai_content == saved[0].content
    assert saved[0].read_model == "gemini-2.5-pro"


def test_open_task_has_empty_choices(session):
    [task_id] = import_tasks(session, task_file(task(answer_format="otwarte", choices=None)))

    assert session.scalar(select(Task.id).where(Task.choices.is_(None))) == task_id


def test_manual_reading_has_no_ai_copy(session):
    import_tasks(session, task_file(read_method="recznie", read_model=None))

    assert session.scalar(select(Task.ai_content)) is None


def test_all_answer_formats_are_accepted(session):
    ids = import_tasks(
        session,
        task_file(
            task(),
            task(
                number=4,
                answer_format="prawda-falsz",
                choices={"1": "Zdanie pierwsze.", "2": "Zdanie drugie."},
                answer="PF",
            ),
            task(
                number=5,
                answer_format="dobieranie",
                choices={"A": "tak", "B": "nie", "1": "bo", "2": "ponieważ", "3": "gdyż"},
                connector="i przecinają się w punkcie $P$",
                answer="A2",
            ),
            task(number=6, subnumber=1, answer_format="otwarte", choices=None, answer="$x=3$"),
            task(number=6, subnumber=2, answer_format="otwarte", choices=None, answer=None),
            task(number=7, answer_format="dwa-wybory", answer="BD"),
        ),
    )

    assert len(ids) == 6


def test_structure_problems_are_listed_together(session):
    broken = task(number=4)
    del broken["max_points"]

    problems = rejected(session, task_file(task(), broken, task(number=5, anwser="C")))

    assert problems == [
        "zadanie 2, pole max_points: brak pola",
        "zadanie 3, pole anwser: nieznane pole",
    ]
    assert task_count(session) == 0


def test_problems_from_different_tasks_are_listed_together(session):
    broken = task(number=4)
    del broken["max_points"]

    problems = rejected(session, task_file(task(content="Oblicz $x"), broken))

    assert problems == [
        "zadanie 1 (maj 2024, nr 3): nieparzysta liczba znaków $",
        "zadanie 2, pole max_points: brak pola",
    ]


def test_one_bad_task_rejects_whole_file(session):
    problems = rejected(session, task_file(task(), task(number=4, content="Oblicz $x")))

    assert problems == ["zadanie 2 (maj 2024, nr 4): nieparzysta liczba znaków $"]
    assert task_count(session) == 0


@pytest.mark.parametrize("latex", [r"\frac{1}{2}", r"2 \times 3", r"x \neq 2"])
def test_single_backslash_from_json_is_caught(session, latex):
    # Tak trafiłby do programu LaTeX zapisany przez Gemini w pliku z jednym ukośnikiem.
    content = json.loads('"Oblicz $' + latex + '$"')

    problems = rejected(session, task_file(task(content=content)))

    assert "zepsuty LaTeX" in problems[0]


@pytest.mark.parametrize(
    ("changes", "problem"),
    [
        ({"answer": "E"}, "etykieta spoza wariantów"),
        ({"choices": None}, "zadanie zamknięte bez wariantów"),
        ({"answer_format": "otwarte"}, "zadanie otwarte nie może mieć wariantów"),
        (
            {"answer_format": "prawda-falsz", "choices": {"1": "a", "2": "b"}, "answer": "PFP"},
            "przy P/F po jednej literze",
        ),
        (
            {"answer_format": "dobieranie", "choices": {"A": "a", "B": "b", "1": "c"}},
            "potrzebny jest connector",
        ),
        ({"connector": "i jest"}, "connector jest tylko przy dobieraniu"),
        ({"answer_format": "dwa-wybory", "answer": "AB"}, "A albo B, potem C albo D"),
        (
            {"answer_format": "dwa-wybory", "choices": {"A": "a", "B": "b", "C": "c"}, "answer": "AC"},
            "warianty to A, B dla pierwszego zdania i C, D dla drugiego",
        ),
        (
            {"answer_format": "dobieranie", "connector": "i jest", "answer": "A"},
            "warianty z literami i z cyframi",
        ),
    ],
)
def test_answer_must_match_choices(session, changes, problem):
    problems = rejected(session, task_file(task(**changes)))

    assert problem in problems[0]


def number_line(**changes):
    figure = {"type": "os-liczbowa", "labels": [0, 1, 3]}
    figure.update(changes)
    return figure


def test_figures_are_saved_as_given(session):
    figures = {
        "A": number_line(intervals=[{"from": None, "to": 3, "to_closed": True}]),
        "B": number_line(intervals=[{"from": 3, "from_closed": True}]),
    }
    import_tasks(session, task_file(task(has_figure=True, figures=figures)))

    assert session.scalar(select(Task.figures)) == figures


def test_unknown_figure_waits_for_its_group(session):
    figures = {"content": {"type": "nieznany"}}
    import_tasks(session, task_file(task(has_figure=True, figures=figures)))

    assert session.scalar(select(Task.figures)) == figures


@pytest.mark.parametrize(
    "changes, problem",
    [
        ({"has_figure": True}, "has_figure ma być true"),
        ({"figures": {"content": {"type": "nieznany"}}}, "has_figure ma być true"),
        ({"has_figure": True, "figures": {"E": number_line()}}, "rysunek E: nie ma takiego"),
        ({"has_figure": True, "figures": {"A": number_line(labels=[])}}, "rysunek A: oś bez"),
        ({"has_figure": True, "figures": {"A": number_line(min=-12)}}, "nieznane pole"),
        (
            {"has_figure": True, "figures": {"A": number_line(intervals=[{"from": 3, "to": -2}])}},
            "rysunek A: przedział od 3 do -2: początek nie jest przed końcem",
        ),
    ],
)
def test_figures_must_fit_the_task(session, changes, problem):
    problems = rejected(session, task_file(task(**changes)))

    assert problem in problems[0]


def test_figure_type_must_be_known(session):
    problems = rejected(
        session, task_file(task(has_figure=True, figures={"content": {"type": "trojkat"}}))
    )

    assert problems == ["zadanie 1, pole figures.content: nieznany rodzaj rysunku"]


def test_number_line_takes_only_integers(session):
    figures = {"content": number_line(labels=[0.5])}
    problems = rejected(session, task_file(task(has_figure=True, figures=figures)))

    assert problems == [
        "zadanie 1, pole figures.content.os-liczbowa.labels.0: to nie jest liczba całkowita"
    ]


def test_unknown_exam_topic_and_source(session):
    assert rejected(session, task_file(exam="matura")) == ["nieznany egzamin matura"]

    problems = rejected(session, task_file(task(source="glowny"), topic="geometria-sferyczna"))

    assert problems == [
        "nieznany temat geometria-sferyczna w egzaminie matura-podstawowa",
        "zadanie 1 (glowny 2024, nr 3): nieznane źródło, dostępne: maj, czerwiec, sierpien, probny",
    ]


def test_task_already_in_database_is_rejected(session):
    import_tasks(session, task_file())

    problems = rejected(session, task_file())

    assert problems[0].startswith("zadanie 1 (maj 2024, nr 3): już jest w bazie")


def test_same_number_in_the_other_formula_is_a_different_task(session):
    import_tasks(session, task_file())
    import_tasks(session, task_file(formula=2015))

    assert sorted(session.scalars(select(Task.formula))) == [2015, 2023]


def test_task_repeated_in_file_is_rejected(session):
    problems = rejected(session, task_file(task(), task()))

    assert problems == ["zadanie 2 (maj 2024, nr 3): powtórzone w pliku"]


def test_not_a_task_file(session):
    assert rejected(session, []) == ["plik: to nie jest obiekt {...}"]


def test_json_in_code_block_is_accepted():
    assert parse_json('```json\n{"exam": "e8"}\n```') == {"exam": "e8"}


def test_broken_json_gets_a_hint():
    # W JSON-ie \s nie jest poprawną sekwencją, więc tekst w ogóle się nie wczyta.
    with pytest.raises(ImportRejected) as error:
        parse_json(r'{"content": "$\sqrt{2}$"}')

    assert "pojedynczy ukośnik" in error.value.problems[0]


def open_task(**changes):
    fields = {
        "answer_format": "otwarte",
        "choices": None,
        "answer": "$x \\in (-3, 1)$",
        "max_points": 2,
        "scoring": {
            "results": [{"expected": "$x \\in (-3, 1)$", "kind": "przedzial"}],
            "rules": "1 pkt – obliczenie pierwiastków.\n2 pkt – zapisanie zbioru $(-3, 1)$.",
        },
    }
    fields.update(changes)
    return task(**fields)


def parts(*points):
    return [
        {"part": str(number), "expected": "$1$", "kind": "liczba", "points": value}
        for number, value in enumerate(points, start=1)
    ]


def test_scoring_is_saved_without_empty_fields(session):
    [task_id] = import_tasks(session, task_file(open_task()))

    scoring = session.get(Task, task_id).scoring
    assert scoring["results"] == [{"expected": "$x \\in (-3, 1)$", "kind": "przedzial"}]
    assert "notes" not in scoring


def test_scoring_only_in_open_tasks(session):
    problems = rejected(session, task_file(task(scoring=open_task()["scoring"])))

    assert problems == [
        "zadanie 1 (maj 2024, nr 3): zasady oceniania (scoring) są tylko przy zadaniu otwartym"
    ]


def test_result_must_be_readable(session):
    data = open_task()
    data["scoring"]["results"][0]["expected"] = "$x=$"

    problems = rejected(session, task_file(data))

    assert problems[0].startswith("zadanie 1 (maj 2024, nr 3): wynik 1: nie da się odczytać")


@pytest.mark.parametrize(
    "results, problem",
    [
        (parts(2), "part jest przy wszystkich wynikach albo przy żadnym, i tylko przy kilku"),
        (parts(1, None), "przy wynikach z part każdy potrzebuje points"),
        (parts(1, 2), "części dają razem 3 pkt, a zadanie ma 2"),
        (
            [{"expected": "$1$", "kind": "liczba", "points": 2}],
            "points jest tylko przy wynikach z part",
        ),
    ],
)
def test_parts_need_their_points(session, results, problem):
    data = open_task()
    data["scoring"]["results"] = results

    assert rejected(session, task_file(data)) == [f"zadanie 1 (maj 2024, nr 3): {problem}"]


def test_parts_with_points_adding_up_are_accepted(session):
    data = open_task()
    data["scoring"]["results"] = parts(1, 1)

    assert import_tasks(session, task_file(data))


def labeled(*labels):
    return [{"label": label, "expected": "$1$", "kind": "liczba"} for label in labels]


@pytest.mark.parametrize(
    "results, problem",
    [
        (labeled(None, None), "przy kilku wynikach bez part każdy potrzebuje label"),
        (labeled("Objętość", None), "przy kilku wynikach bez part każdy potrzebuje label"),
        (labeled("Objętość"), "label jest tylko przy kilku wynikach bez part"),
        (
            [{**result, "label": "Luka"} for result in parts(1, 1)],
            "label jest tylko przy kilku wynikach bez part",
        ),
        (labeled("Pole $P$", "Objętość"), "label to zwykły tekst, bez $"),
    ],
)
def test_several_results_without_parts_need_labels(session, results, problem):
    data = open_task()
    data["scoring"]["results"] = results

    assert rejected(session, task_file(data)) == [f"zadanie 1 (maj 2024, nr 3): {problem}"]


def test_labeled_results_are_accepted(session):
    data = open_task()
    data["scoring"]["results"] = labeled("Objętość", "Pole powierzchni całkowitej")

    assert import_tasks(session, task_file(data))


@pytest.mark.parametrize(
    "result",
    [
        {"expected": "$28$", "kind": "liczba", "unit_required": True},
        {"expected": "$x=28\\text{ cm}$", "kind": "rownanie", "unit_required": True},
    ],
)
def test_unit_required_only_with_unit(session, result):
    data = open_task()
    data["scoring"]["results"] = [result]

    assert rejected(session, task_file(data)) == [
        "zadanie 1 (maj 2024, nr 3): wynik 1: unit_required tylko przy liczbie z jednostką, np. 28 cm^2"
    ]


def test_unit_required_with_unit_is_accepted(session):
    data = open_task()
    data["scoring"]["results"] = [
        {"expected": "$28\\text{ cm}^2$", "kind": "liczba", "unit_required": True}
    ]

    assert import_tasks(session, task_file(data))


def test_proof_has_no_results(session):
    data = open_task()
    data["scoring"]["results"] = []

    assert import_tasks(session, task_file(data))
