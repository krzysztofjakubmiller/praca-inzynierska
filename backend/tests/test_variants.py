import pytest

from app.equivalence import Unreadable
from app.export_for_templates import tasks_for_templates
from app.import_templates import import_templates, summary
from app.models import Task, TaskTemplate
from app.practice import scored_points
from app.variants import (
    CHECK_DRAWS,
    Template,
    all_values,
    check_template,
    has_equal_choices,
    draw_values,
    pick_variant,
    pick_version,
    render,
    task_with_variant,
    variant_of,
)
from tests.test_task import make_task

POWERS = dict(
    content="Liczba $2^{3} \\cdot 2^{4}$ jest równa",
    answer_format="wielokrotny-wybor",
    choices={"A": "$2^{7}$", "B": "$2^{12}$", "C": "$4^{7}$", "D": "$4^{12}$"},
    answer="A",
)


def powers_template(**changes):
    template = {
        "params": {"a": {"from": 2, "to": 5}, "b": {"from": 2, "to": 9}, "c": {"from": 2, "to": 9}},
        "conditions": ["b != c"],
        "content": "Liczba $[[a]]^{[[b]]} \\cdot [[a]]^{[[c]]}$ jest równa",
        "choices": {
            "A": "$[[a]]^{[[b + c]]}$",
            "B": "$[[a]]^{[[b*c]]}$",
            "C": "$[[a^2]]^{[[b + c]]}$",
            "D": "$[[a^2]]^{[[b*c]]}$",
        },
        "answer": "A",
        "original": {"a": 2, "b": 3, "c": 4},
    }
    template.update(changes)
    return template


def test_good_template_passes():
    result = check_template(Task(**POWERS), powers_template())

    assert result["problems"] == []
    assert result["passed"] is True
    assert result["successful"] > 150
    assert result["distinct"] >= 5


def test_two_choices_compare_answers_within_each_question():
    task = Task(
        answer_format="dwa-wybory",
        content="Dane są liczby $2$ oraz $8$.",
        choices={"A": "$2$", "B": "$3$", "C": "$8$", "D": "$2$"},
        answer="AC",
    )
    template = {
        "params": {"a": {"from": 2, "to": 9}},
        "content": "Dane są liczby $[[a]]$ oraz $8$.",
        "choices": {"A": "$[[a]]$", "B": "$[[a+1]]$", "C": "$8$", "D": "$[[a]]$"},
        "answer": "AC",
        "original": {"a": 2},
    }

    check = check_template(task, template)
    assert check["passed"], check["problems"]
    variant = draw_values(Template.model_validate(template), 1, task.answer_format)
    assert variant is not None
    rendered = render(Template.model_validate(template), variant)
    assert rendered["choices"]["A"] == rendered["choices"]["D"]
    assert not has_equal_choices(rendered, task.answer_format)

    rendered["choices"]["B"] = rendered["choices"]["A"]
    assert has_equal_choices(rendered, task.answer_format)

    template["answer"] = task.answer = "AB"
    assert not check_template(task, template)["passed"]
    template["answer"] = task.answer = "AC"
    del template["choices"]["D"], task.choices["D"]
    assert not check_template(task, template)["passed"]


def matching_template():
    return {
        "params": {"n": {"from": 2, "to": 9}},
        "content": "Liczba $[[2*n]]$ jest",
        "choices": {
            "1": "dzieli się przez $[[n]]$.",
            "2": "$[[n]]$",
            "3": "$[[n+1]]$",
            "A": "$[[n]]$",
            "B": "parzysta",
        },
        "answer": "B1",
        "original": {"n": 2},
    }


def matching_task():
    original = render(Template.model_validate(matching_template()), {"n": 2})
    return dict(
        answer_format="dobieranie",
        content=original["content"],
        choices=original["choices"],
        answer="B1",
        connector="bo",
    )


def test_matching_compares_answers_within_each_question():
    task = Task(**matching_task())
    template = matching_template()

    check = check_template(task, template)
    assert check["passed"], check["problems"]

    rendered = render(Template.model_validate(template), {"n": 5})
    assert rendered["choices"]["A"] == rendered["choices"]["2"]
    assert not has_equal_choices(rendered, "dobieranie")
    rendered["choices"]["3"] = rendered["choices"]["2"]
    assert has_equal_choices(rendered, "dobieranie")


@pytest.mark.parametrize("key", ["B", "1B", "B4", "AB", "12", "B12"])
def test_matching_key_is_a_letter_and_a_digit(key):
    task = Task(**matching_task() | {"answer": key})
    problems = check_template(task, matching_template() | {"answer": key})["problems"]

    assert any("klucz to litera i cyfra" in problem for problem in problems)


def test_true_false_template_keeps_the_key_of_the_original():
    task = Task(
        content="Oceń prawdziwość stwierdzeń.",
        answer_format="prawda-falsz",
        choices={"1": "Liczba $12$ jest podzielna przez $3$.", "2": "Liczba $12$ jest pierwsza."},
        answer="PF",
    )
    template = {
        "params": {"a": {"from": 2, "to": 9}, "b": {"from": 2, "to": 9}},
        "computed": {"n": "a*b"},
        "content": "Oceń prawdziwość stwierdzeń.",
        "choices": {
            "1": "Liczba $[[n]]$ jest podzielna przez $[[a]]$.",
            "2": "Liczba $[[n]]$ jest pierwsza.",
        },
        "answer": "PF",
        "original": {"a": 3, "b": 4},
    }

    result = check_template(task, template)

    assert result["problems"] == []
    assert result["distinct"] >= 5


# Tak klucze zwraca JSONB: krótsze najpierw, więc o przychodzi przed d2 i d3, z których korzysta.
def test_computed_values_do_not_depend_on_key_order():
    template = Template.model_validate(
        powers_template(computed={"o": "d2 + d3", "d2": "2*a", "d3": "d2 + 1"})
    )

    assert all_values(template, {"a": 2, "b": 3, "c": 4})["o"] == 9


def test_computed_values_that_need_each_other_are_an_error():
    template = Template.model_validate(powers_template(computed={"x": "y + 1", "y": "x - 1"}))

    with pytest.raises(Unreadable, match="zależą od siebie"):
        all_values(template, {"a": 2, "b": 3, "c": 4})


def test_template_must_give_the_original_back():
    content = "Liczba $[[a]]^{[[b]]} \\cdot [[a]]^{[[c]]}$ wynosi"
    problems = check_template(Task(**POWERS), powers_template(content=content))["problems"]

    assert problems[0].startswith("treść dla liczb z oryginału: „")


def test_wrong_original_choice_is_named():
    choices = powers_template()["choices"] | {"B": "$[[a]]^{[[b*c + 1]]}$"}
    problems = check_template(Task(**POWERS), powers_template(choices=choices))["problems"]

    assert problems == ["odpowiedź B dla liczb z oryginału: „$2^{13}$” zamiast „$2^{12}$”"]


def test_draws_with_equal_choices_are_skipped():
    # Bez warunku b != c przy b = c = 2 odpowiedzi A i B to ta sama potęga a^4.
    template = powers_template(conditions=[])
    result = check_template(Task(**POWERS), template)

    assert result["passed"] is True
    assert result["successful"] < CHECK_DRAWS
    for seed in range(30):
        variant = draw_values(Template.model_validate(template), seed)
        assert not has_equal_choices(render(Template.model_validate(template), variant))


def test_choices_equal_in_value_are_equal():
    assert has_equal_choices({"choices": {"A": "$4^{6}$", "B": "$2^{12}$", "C": "$3$"}})
    assert not has_equal_choices({"choices": {"A": "$4^{6}$", "B": "$2^{13}$", "C": "tak"}})


def test_two_correct_choices_may_be_the_same_formula():
    choices = {"A": "$-x^2-9$", "B": "$-(x-3)^2$", "C": "$-x^2+6x-9$"}
    wrong_twice = choices | {"D": "$-(x+3)^2$", "E": "$-x^2-6x-9$"}

    assert not has_equal_choices({"choices": choices, "answer": "BC"})
    assert not has_equal_choices({"choices": wrong_twice, "answer": "BC"})
    assert has_equal_choices({"choices": choices, "answer": "AB"})
    assert has_equal_choices({"choices": choices, "answer": "B"})


def test_choices_that_are_figures_are_compared_by_figure():
    def plane(top):
        graph = {"kind": "kwadratowa", "through": [[-1, 0], [0, top], [1, 0]]}
        return {"type": "uklad-wspolrzednych", "x": [-5, 5], "y": [-5, 5], "graphs": [graph]}

    choices = {"A": "", "B": ""}

    assert not has_equal_choices({"choices": choices, "figures": {"A": plane(1), "B": plane(-1)}})
    assert has_equal_choices({"choices": choices, "figures": {"A": plane(1), "B": plane(1)}})


def test_data_on_the_figure_count_as_different_variants():
    task = Task(
        **POWERS | {"figures": {"content": {"type": "os-liczbowa", "labels": [0, 3]}}, "has_figure": True}
    )
    template = powers_template(
        content=POWERS["content"],
        choices=POWERS["choices"],
        figures={"content": {"type": "os-liczbowa", "labels": [0, "[[b]]"]}},
    )

    assert check_template(task, template)["problems"] == []


def test_same_data_in_every_draw_fails():
    template = powers_template(content=POWERS["content"], choices=POWERS["choices"])

    assert check_template(Task(**POWERS), template)["problems"] == [
        "warianty z różnymi danymi: 0, potrzeba co najmniej 5"
    ]


def test_variant_seen_like_the_original_is_not_a_variant():
    params = {"a": {"one_of": [2]}, "b": {"one_of": [3, 4]}, "c": {"one_of": [3, 4]}}
    template = powers_template(params=params)

    assert check_template(Task(**POWERS), template)["distinct"] == 1
    for seed in range(10):
        assert draw_values(Template.model_validate(template), seed) == {"a": 2, "b": 4, "c": 3}


@pytest.mark.parametrize(
    "condition, problem",
    [
        ("d > 0", "nieznana nazwa d w wyrażeniu d > 0"),
        ("__import__('os')", "niedozwolone znaki w wyrażeniu __import__('os')"),
        ("pi.n(20) > 0", "kropka poza ułamkiem dziesiętnym w wyrażeniu pi.n(20) > 0"),
        ("b + c", "warunek b + c nie daje prawdy ani fałszu"),
    ],
)
def test_bad_condition_is_reported(condition, problem):
    problems = check_template(Task(**POWERS), powers_template(conditions=[condition]))["problems"]

    assert problems[0].startswith(problem)


def test_decimal_point_is_allowed_in_template():
    template = powers_template(conditions=["b != c", "b > 0.5", "c > .5"])

    assert check_template(Task(**POWERS), template)["problems"] == []


def test_gcd_is_counted_for_drawn_numbers():
    template = Template.model_validate(powers_template(conditions=["b != c", "gcd(b, c) == 2"]))

    for seed in range(5):
        variant = draw_values(template, seed)
        assert variant["b"] % 2 == 0 and variant["c"] % 2 == 0


def test_power_tower_is_not_computed():
    template = powers_template(content="$[[a^(b^(c^9))]]$")

    assert check_template(Task(**POWERS), template)["problems"][0].startswith(
        "oryginał: nie da się policzyć wyrażenia a^(b^(c^9))"
    )


def test_template_format_errors_are_described():
    template = powers_template(original={"a": 2, "b": 3})
    problems = check_template(Task(**POWERS), template)["problems"]

    assert problems == ["szablon: Value error, original ma mieć wartość każdego parametru i nic więcej"]


def test_impossible_conditions_give_no_variant():
    template = powers_template(conditions=["b < 0"])

    assert check_template(Task(**POWERS), template)["problems"][-1] == (
        "żadne losowanie nie daje poprawnego wariantu"
    )
    assert draw_values(Template.model_validate(template), seed=1) is None


def test_drawing_repeats_for_the_same_seed():
    template = Template.model_validate(powers_template())

    assert draw_values(template, seed=5) == draw_values(template, seed=5)


def test_decimal_format():
    assert render(
        Template.model_validate(
            powers_template(content="$[[a/4 | dziesietnie]]$, $[[-a/8 | dziesietnie]]$")
        ),
        {"a": 3, "b": 2, "c": 5},
    )["content"] == "$0{,}75$, $-0{,}375$"


def test_root_degree_and_braces_from_the_variant():
    task = Task(**POWERS | {"content": "Liczba $\\sqrt[3]{2^8}$"})
    template = powers_template(content="Liczba $\\sqrt[[[b]]]{[[a]]^{[[c+4]]}}$")

    assert check_template(task, template)["problems"] == []
    assert render(Template.model_validate(template), {"a": 2, "b": 5, "c": 9})["content"] == (
        "Liczba $\\sqrt[5]{2^{13}}$"
    )


def test_thousands_format_like_cke():
    template = Template.model_validate(
        powers_template(content="$[[a*325 | tysiace]]$, $[[a*3250 | tysiace]]$, $[[-a*500000 | tysiace]]$")
    )

    assert render(template, {"a": 4, "b": 2, "c": 5})["content"] == (
        "$1300$, $13\\,000$, $-2\\,000\\,000$"
    )


def test_word_format_like_cke():
    template = Template.model_validate(powers_template(content="Jest [[a | slownie]] razy większy"))

    assert render(template, {"a": 3, "b": 2, "c": 5})["content"] == "Jest trzy razy większy"
    too_big = Template.model_validate(powers_template(content="[[a*5 | slownie]]"))
    with pytest.raises(Unreadable):
        render(too_big, {"a": 3, "b": 2, "c": 5})


SUM = dict(
    content="Liczba $3^{5} + 3^{5} + 3^{5}$ jest równa",
    answer_format="wielokrotny-wybor",
    choices={"A": "$3^{15}$", "B": "$3^{6}$", "C": "$9^{5}$", "D": "$9^{15}$"},
    answer="B",
)


def sum_template(**changes):
    template = {
        "params": {"b": {"one_of": [3, 4]}, "n": {"from": 5, "to": 20}},
        "texts": {
            "suma": {
                "by": "b",
                "values": {
                    "3": "3^{[[n]]} + 3^{[[n]]} + 3^{[[n]]}",
                    "4": "4^{[[n]]} + 4^{[[n]]} + 4^{[[n]]} + 4^{[[n]]}",
                },
            }
        },
        "content": "Liczba $[[suma]]$ jest równa",
        "choices": {
            "A": "$[[b]]^{[[b*n]]}$",
            "B": "$[[b]]^{[[n + 1]]}$",
            "C": "$[[b^2]]^{[[n]]}$",
            "D": "$[[b^2]]^{[[b*n]]}$",
        },
        "answer": "B",
        "original": {"b": 3, "n": 5},
    }
    template.update(changes)
    return template


def test_text_chosen_by_param_value():
    template = Template.model_validate(sum_template())

    assert render(template, {"b": 4, "n": 7})["content"] == (
        "Liczba $4^{7} + 4^{7} + 4^{7} + 4^{7}$ jest równa"
    )
    assert check_template(Task(**SUM), sum_template())["passed"] is True


def test_text_needs_a_version_for_every_value_of_its_param():
    texts = {"suma": {"by": "b", "values": {"3": "3^{[[n]]} + 3^{[[n]]} + 3^{[[n]]}"}}}

    result = check_template(Task(**SUM), sum_template(texts=texts))

    assert result["passed"] is False
    assert "nie ma wersji dla b = 4" in result["problems"][0]


def test_decimal_format_needs_a_finite_decimal():
    template = Template.model_validate(powers_template(content="$[[a/3 | dziesietnie]]$"))

    with pytest.raises(Unreadable):
        render(template, {"a": 1, "b": 2, "c": 3})


def test_figure_numbers_come_from_the_variant():
    figures = {"content": {"type": "os-liczbowa", "labels": [0, 3]}}
    task = Task(**POWERS | {"figures": figures, "has_figure": True})
    template = powers_template(figures={"content": {"type": "os-liczbowa", "labels": [0, "[[b]]"]}})

    assert check_template(task, template)["passed"] is True
    assert render(Template.model_validate(template), {"a": 2, "b": 7, "c": 4})["figures"] == {
        "content": {"type": "os-liczbowa", "labels": [0, 7]}
    }


def open_task():
    return Task(
        content="Rozwiąż równanie $2x = 3$.",
        answer_format="otwarte",
        choices=None,
        answer="$x=1{,}5$",
        scoring={
            "results": [{"expected": "$x=1{,}5$", "kind": "liczba"}],
            "rules": "1 pkt za przeniesienie $3$ na drugą stronę, 2 pkt za $x=1{,}5$.",
        },
    )


def open_template(**scoring_changes):
    scoring = {
        "results": [{"expected": "$x=[[x]]$", "kind": "liczba"}],
        "rules": "1 pkt za przeniesienie $[[b]]$ na drugą stronę, 2 pkt za $x=[[x | dziesietnie]]$.",
    }
    return {
        "params": {"a": {"one_of": [2, 4, 5, 8]}, "b": {"from": 1, "to": 9}},
        "computed": {"x": "b / a"},
        "content": "Rozwiąż równanie $[[a]]x = [[b]]$.",
        "answer": "$x=[[x]]$",
        "scoring": scoring | scoring_changes,
        "original": {"a": 2, "b": 3},
    }


def test_open_task_result_may_be_written_differently():
    assert check_template(open_task(), open_template())["problems"] == []


def test_scoring_rules_get_numbers_of_the_variant():
    rendered = render(Template.model_validate(open_template()), {"a": 4, "b": 3})

    assert rendered["scoring"]["results"] == [{"expected": "$x=\\frac{3}{4}$", "kind": "liczba"}]
    assert rendered["scoring"]["rules"] == (
        "1 pkt za przeniesienie $3$ na drugą stronę, 2 pkt za $x=0{,}75$."
    )


def test_scoring_takes_texts_chosen_by_param_value():
    template = open_template(
        rules="1 pkt za podzielenie $[[b]]$ na [[czesci]].",
        notes="Za podział na inne części niż [[czesci]] jest 0 pkt.",
        results=[{"expected": "$x=[[x]]$ ([[czesci]])", "kind": "liczba"}],
    )
    template["params"]["a"] = {"one_of": [2, 4]}
    template["texts"] = {"czesci": {"by": "a", "values": {"2": "połowy", "4": "ćwiartki"}}}

    scoring = render(Template.model_validate(template), {"a": 4, "b": 3})["scoring"]

    assert scoring["rules"] == "1 pkt za podzielenie $3$ na ćwiartki."
    assert scoring["notes"] == "Za podział na inne części niż ćwiartki jest 0 pkt."
    assert scoring["results"][0]["expected"] == "$x=\\frac{3}{4}$ (ćwiartki)"


def test_texts_do_not_change_scoring_that_does_not_use_them():
    without = open_template(notes="Za samo $[[x]]$ jest 1 pkt.")
    with_unused = without | {
        "params": {"a": {"one_of": [2, 4]}, "b": {"from": 1, "to": 9}},
        "texts": {"czesci": {"by": "a", "values": {"2": "połowy", "4": "ćwiartki"}}},
    }
    params = {"a": 4, "b": 3}

    scoring = render(Template.model_validate(without), params)["scoring"]

    assert scoring == {
        "results": [{"expected": "$x=\\frac{3}{4}$", "kind": "liczba"}],
        "rules": "1 pkt za przeniesienie $3$ na drugą stronę, 2 pkt za $x=0{,}75$.",
        "notes": "Za samo $\\frac{3}{4}$ jest 1 pkt.",
    }
    assert render(Template.model_validate(with_unused), params)["scoring"] == scoring


def test_scoring_must_give_the_original_back():
    rules = "1 pkt za przeniesienie $[[b]]$ na drugą stronę."
    problems = check_template(open_task(), open_template(rules=rules))["problems"]

    assert problems[0].startswith("zasady oceniania, pole rules: „")


def test_wrong_result_kind_is_reported():
    results = [{"expected": "$x=[[x]]$", "kind": "wartosci"}]
    problems = check_template(open_task(), open_template(results=results))["problems"]

    assert problems == ["wynik 1: inne pole kind niż w zadaniu"]


def test_import_stores_every_template_with_its_result(session):
    good = make_task(session, number=1, **POWERS)
    bad = make_task(session, number=2, **POWERS)
    data = {
        "read_method": "inne-ai",
        "read_model": "model-testowy",
        "templates": [
            {"task": good.id, "template": powers_template()},
            {"task": bad.id, "template": powers_template(answer="B")},
            {"task": 999999, "template": powers_template()},
            {"task": good.id + 1000, "skip": "dowód"},
        ],
    }

    results = import_templates(session, data)

    assert [result.get("passed") for result in results] == [True, False, False, None]
    row = session.get(TaskTemplate, good.id)
    assert row.review_status == "do-sprawdzenia"
    assert row.ai_body == row.body == powers_template()
    assert session.get(TaskTemplate, bad.id).check_result["passed"] is False
    assert summary(results)[-1] == "Przeszło 1 z 3 szablonów, pominięte: 1."


def test_digit_glued_to_a_parameter_is_a_problem():
    # Dla oryginału a = 2 wychodzi poprawne 20, więc samo porównanie z zadaniem tego nie widzi.
    content = "Liczba $[[a]]^{[[b]]} \\cdot [[a]]^{[[c]]}$ jest równa, gdzie $20 = [[a]]0$"
    task = Task(**(POWERS | {"content": content.replace("[[a]]", "2").replace("[[b]]", "3").replace("[[c]]", "4")}))
    problems = check_template(task, powers_template(content=content))["problems"]
    assert problems == ["cyfra dopisana do parametru: [[a]]0"]


def test_manual_fix_keeps_the_ai_copy(session):
    task = make_task(session, number=1, **POWERS)
    from_ai = powers_template(conditions=[])
    ai_file = {"read_method": "gemini", "read_model": "gemini-2.5-pro"}
    import_templates(session, ai_file | {"templates": [{"task": task.id, "template": from_ai}]})

    fixed = [{"task": task.id, "template": powers_template()}]
    import_templates(session, {"read_method": "recznie", "templates": fixed})

    row = session.get(TaskTemplate, task.id)
    assert (row.ai_body, row.body) == (from_ai, powers_template())
    assert (row.read_method, row.read_model) == ("gemini", "gemini-2.5-pro")
    assert row.check_result["passed"] is True


def test_checked_template_is_not_overwritten(session):
    task = make_task(session, number=1, **POWERS)
    data = {"read_method": "recznie", "templates": [{"task": task.id, "template": powers_template()}]}
    import_templates(session, data)
    session.get(TaskTemplate, task.id).review_status = "sprawdzone"

    results = import_templates(session, data)

    assert results[0]["problems"] == ["zadanie ma już sprawdzony szablon, nie nadpisuję"]


def test_export_lists_tasks_without_checked_template(session):
    first = make_task(session, number=1, review_status="sprawdzone", **POWERS)
    second = make_task(session, number=2, review_status="sprawdzone", **POWERS)
    make_task(session, number=3, **POWERS)
    session.add(
        TaskTemplate(
            task_id=second.id,
            body={},
            read_method="recznie",
            review_status="sprawdzone",
            check_result={},
        )
    )
    session.flush()

    tasks = tasks_for_templates(session, "matura-podstawowa", "logarytmy")

    assert tasks == [{"task": first.id} | POWERS]


def test_student_gets_variants_only_from_checked_template(session):
    task = make_task(session, number=1, **POWERS)
    entries = [{"task": task.id, "template": powers_template()}]
    import_templates(session, {"read_method": "recznie", "templates": entries})

    assert pick_variant(session, task, seed=3) is None

    session.get(TaskTemplate, task.id).review_status = "sprawdzone"
    variant = pick_variant(session, task, seed=3)

    assert variant is not None
    assert variant_of(session, task, variant)["answer"] == "A"


def test_open_task_variant_is_scored_with_the_variant_result(session):
    original = open_task()
    task = make_task(
        session,
        number=1,
        content=original.content,
        answer_format="otwarte",
        answer=original.answer,
        scoring=original.scoring,
    )
    entries = [{"task": task.id, "template": open_template()}]
    import_templates(session, {"read_method": "recznie", "templates": entries})
    session.get(TaskTemplate, task.id).review_status = "sprawdzone"

    shown = task_with_variant(session, task, {"a": 4, "b": 3})

    assert shown.scoring["results"] == [{"expected": "$x=\\frac{3}{4}$", "kind": "liczba"}]
    assert task.scoring["results"][0]["expected"] == "$x=1{,}5$"


@pytest.mark.parametrize(
    "variant",
    [
        {"a": 2, "b": 3, "c": 3},
        {"a": 2, "b": 3, "c": 40},
        {"a": 2, "b": 3},
        {"a": "sqrt(2)", "b": 3, "c": 4},
        {"a": "x", "b": 3, "c": 4},
    ],
)
def test_variant_from_the_browser_must_come_from_the_template(session, variant):
    task = make_task(session, number=1, **POWERS)
    session.add(
        TaskTemplate(
            task_id=task.id,
            body=powers_template(),
            read_method="recznie",
            review_status="sprawdzone",
            check_result={},
        )
    )
    session.flush()

    with pytest.raises(ValueError):
        variant_of(session, task, variant)


def checked(session, template):
    task = make_task(session, number=1, **POWERS)
    session.add(
        TaskTemplate(
            task_id=task.id,
            body=template,
            read_method="recznie",
            review_status="sprawdzone",
            check_result={},
        )
    )
    session.flush()
    return task


def test_choices_are_shuffled_with_the_key(session):
    template = powers_template()
    task = checked(session, template)
    orders = set()
    for seed in range(20):
        variant = pick_variant(session, task, seed)
        shown = variant_of(session, task, variant)
        plain = render(Template.model_validate(template), variant)

        assert list(shown["choices"]) == ["A", "B", "C", "D"]
        assert sorted(shown["choices"].values()) == sorted(plain["choices"].values())
        assert shown["choices"][shown["answer"]] == plain["choices"]["A"]
        assert variant_of(session, task, variant) == shown
        orders.add(tuple(shown["choices"].values()).index(plain["choices"]["A"]))

    assert len(orders) > 1


def test_matching_variant_keeps_the_order_and_is_scored_with_its_key(session):
    template = matching_template()
    task = make_task(session, number=1, **matching_task())
    session.add(
        TaskTemplate(
            task_id=task.id,
            body=template,
            read_method="recznie",
            review_status="sprawdzone",
            check_result={},
        )
    )
    session.flush()
    for seed in range(20):
        variant = pick_variant(session, task, seed)
        shown = task_with_variant(session, task, variant)

        assert shown.choices == render(Template.model_validate(template), variant)["choices"]
        assert shown.connector == "bo"
        assert scored_points(shown, "B1", None) == 1
        assert scored_points(shown, "B2", None) == 0


def test_figure_of_a_choice_moves_with_it(session):
    figures = {"A": {"type": "os-liczbowa", "labels": [0, "[[b + c]]"]}}
    task = checked(session, powers_template(figures=figures))
    variant = pick_variant(session, task, seed=4)

    shown = variant_of(session, task, variant)

    assert list(shown["figures"]) == [shown["answer"]]


# Oryginał i 9 wariantów: a od 3 do 11.
def task_with_nine_variants(session):
    params = {"a": {"from": 2, "to": 11}, "b": {"one_of": [3]}, "c": {"one_of": [4]}}
    task = make_task(session, review_status="sprawdzone", **POWERS)
    session.add(
        TaskTemplate(
            task_id=task.id,
            body=powers_template(params=params),
            read_method="recznie",
            review_status="sprawdzone",
            check_result={},
        )
    )
    session.flush()
    return task, [None] + [{"a": a, "b": 3, "c": 4} for a in range(3, 12)]


def test_original_and_every_variant_are_equally_likely(session):
    task, versions = task_with_nine_variants(session)

    drawn = [pick_version(session, task, seed, []) for seed in range(1000)]

    counts = [drawn.count(version) for version in versions]
    assert sum(counts) == 1000
    assert all(60 < count < 140 for count in counts)


def test_done_versions_do_not_come_back_until_all_are_done(session):
    task, versions = task_with_nine_variants(session)

    left = [pick_version(session, task, seed, versions[:8]) for seed in range(200)]
    all_done = [pick_version(session, task, seed, versions) for seed in range(200)]

    assert {version["a"] for version in left} == {10, 11}
    assert all(version in all_done for version in versions)
