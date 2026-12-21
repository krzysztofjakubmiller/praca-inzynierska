import re

import pytest
from pydantic import TypeAdapter, ValidationError

from app.figures import (
    Figure,
    figure_problems,
    figures_json,
    figures_text,
    figures_with_points,
    without_hidden_names,
)

FIGURE = TypeAdapter(Figure)


def problems(data):
    return figure_problems(FIGURE.validate_python(data))


def plane(**changes):
    figure = {"type": "uklad-wspolrzednych", "x": [-5, 3], "y": [-4, 4]}
    figure.update(changes)
    return figure


def test_coordinate_plane_keeps_its_json():
    data = plane(
        graphs=[
            {"kind": "liniowa", "through": [[-2, 0], [0, -4]]},
            {"kind": "kwadratowa", "through": [[-1, 9], [0, 8], [2, 0]], "from": 0, "to": 2.5},
            {"kind": "liniowa", "through": [[1, 3], [2, 3]], "from": 1, "to": 2, "from_closed": False},
        ],
        points=[[0, 4]],
        angles=[{"vertex": [-2, 0], "from": [1, 0], "to": [-3, 2], "radius": 1.5}],
        texts=[{"text": "$y=f(x)$", "at": [-3, 4.5]}],
    )

    assert figures_json({"content": FIGURE.validate_python(data)}) == {"content": data}
    assert problems(data) == []


@pytest.mark.parametrize(
    "changes, problem",
    [
        ({"x": [1, 5]}, "zakres x od 1 do 5 musi zawierać 0"),
        ({"x": [5, 5], "axes": False}, "zakres x od 5 do 5: początek nie jest przed końcem"),
        ({"x_labels": [7]}, "podpis 7 poza osią x"),
        (
            {"graphs": [{"kind": "kwadratowa", "through": [[0, 0], [1, 1], [2, 2]]}]},
            "parabola przez punkty (0, 0), (1, 1), (2, 2): punkty leżą na prostej",
        ),
        (
            {"graphs": [{"kind": "liniowa", "through": [[1, 0], [1, 3]]}]},
            "wykres przez punkty (1, 0), (1, 3): dwa punkty mają ten sam x",
        ),
        (
            {"graphs": [{"kind": "liniowa", "through": [[0, 0], [1, 1]], "from": 2, "to": 1}]},
            "wykres od 2 do 1: początek nie jest przed końcem",
        ),
        (
            {"graphs": [{"kind": "liniowa", "through": [[0, 0], [1, 1]], "to_closed": True}]},
            "wykres przez punkty (0, 0), (1, 1): kółko to_closed bez to",
        ),
        (
            {"graphs": [{"kind": "wzor", "formula": "2x", "from": 1, "to": -1}]},
            "wykres 2x od 1 do -1: początek nie jest przed końcem",
        ),
        (
            {"angles": [{"vertex": [0, 0], "from": [0, 0], "to": [1, 1]}]},
            "ramię kąta zaczyna się i kończy w wierzchołku",
        ),
        (
            {
                "graphs": [
                    {"kind": "liniowa", "through": [[-4, -1], [0, 3]], "from": -4, "to": 0, "to_closed": True},
                    {"kind": "liniowa", "through": [[0, 3], [3, 0]], "from": 0, "to": 3, "from_closed": False},
                ]
            },
            "puste i pełne kółko w tym samym punkcie (0, 3)",
        ),
        (
            {"graphs": [{"kind": "kwadratowa", "through": [[-1, 1], [0, 0], [1, 1]], "from": 0, "to": 3, "to_closed": True}]},
            "koniec wykresu (3, 9) poza kratką",
        ),
    ],
)
def test_coordinate_plane_problems(changes, problem):
    assert problems(plane(**changes)) == [problem]


def test_formula_graph_keeps_only_the_formula_and_gets_points_when_sent():
    data = plane(
        x_name="t",
        graphs=[{"kind": "wzor", "formula": "\\frac{12x-84}{x-8}", "from": 0, "to": 7}],
        circles=[{"center": [1, -1], "radius": 0.5}],
        segments=[{"from": [-5, 3], "to": [3, 3], "dashed": True}],
    )

    saved = figures_json({"content": FIGURE.validate_python(data)})
    points = figures_with_points(saved)["content"]["graphs"][0]["points"]

    assert saved == {"content": data}
    assert len(points) == 201
    assert points[0] == (0, 10.5)
    assert points[-1] == (7, 0)
    assert problems(data) == []


@pytest.mark.parametrize(
    "formula, error",
    [
        ("\\frac{1}{x}", "wzór \\frac{1}{x} nie ma wartości dla x=0"),
        ("x+t", "wzór x+t może zawierać tylko zmienną x"),
        ("y=2x", "nie da się odczytać wzoru y=2x"),
    ],
)
def test_formula_graph_rejects_formula_it_cannot_draw(formula, error):
    with pytest.raises(ValidationError, match=re.escape(error)):
        FIGURE.validate_python(plane(graphs=[{"kind": "wzor", "formula": formula, "from": -1, "to": 1}]))


def test_plane_figure_refers_only_to_its_points():
    data = {
        "type": "figura",
        "points": {"A": [0, 0], "B": [4, 0], "C": [4, 4]},
        "names": ["A", "D"],
        "polygons": [{"points": ["A", "B"], "fill": True}],
        "segments": [{"from": "A", "to": "E", "label": "$2x$"}],
        "dimensions": [{"from": [0, -1], "to": [4, -1], "label": "400 m"}],
        "angles": [{"vertex": "B", "from": "A", "to": "F", "right": True}],
    }

    assert problems(data) == [
        "nie ma punktu D",
        "nie ma punktu E",
        "nie ma punktu F",
        "wielokąt AB ma mniej niż 3 punkty",
    ]


def test_solid_needs_eight_names_for_its_vertices():
    data = {
        "type": "bryla",
        "solid": "prostopadloscian",
        "a": 1,
        "b": 1,
        "h": 2,
        "names": list("ABCDEF"),
        "edge_labels": [{"from": "A", "to": "H", "label": "$x$"}],
    }

    assert problems(data) == [
        "bryła ma 8 wierzchołków w names, a nazw jest 6",
        "AH nie jest krawędzią bryły; podpisz go w segments",
    ]


def test_solid_needs_its_parameters():
    assert problems({"type": "bryla", "solid": "ostroslup", "n": 4, "a": 6}) == [
        "brakuje parametru h"
    ]


def test_pyramid_with_extra_points_and_marks():
    data = {
        "type": "bryla",
        "solid": "ostroslup",
        "n": 4,
        "a": 6,
        "h": 4,
        "names": ["A", "B", "C", "D", "S"],
        "points": {"O": {"midpoint": ["A", "C"]}, "M": {"midpoint": ["B", "C"]}},
        "segments": [{"from": "S", "to": "O", "dashed": True}, {"from": "S", "to": "M", "label": "$6$"}],
        "polygons": [{"points": ["S", "O", "M"], "fill": True}],
        "angles": [{"vertex": "O", "from": "M", "to": "S", "right": True}],
        "edge_labels": [{"from": "A", "to": "B", "label": "$6$"}],
    }

    assert figures_json({"content": FIGURE.validate_python(data)}) == {"content": data}
    assert problems(data) == []

    data["edge_labels"] = [{"from": "A", "to": "C", "label": "$x$"}]
    data["points"]["P"] = {"base": 270}
    assert problems(data) == [
        "punkt P: base i top są tylko dla walca, stożka i kuli",
        "AC nie jest krawędzią bryły; podpisz go w segments",
    ]


def test_cylinder_points_lie_on_its_bases():
    data = {
        "type": "bryla",
        "solid": "walec",
        "r": 2,
        "h": 3,
        "points": {"A": {"base": 200}, "D": {"top": 200}, "B": {"base": 340}},
        "polygons": [{"points": ["A", "B", "D"], "fill": True}],
        "angles": [{"vertex": "B", "from": "A", "to": "D", "label": "$30^\\circ$"}],
    }

    assert problems(data) == []


def test_plane_figure_takes_only_known_fill_colors():
    data = {
        "type": "figura",
        "points": {"A": [0, 0], "B": [4, 0], "C": [4, 4]},
        "polygons": [{"points": ["A", "B", "C"], "fill": "niebieski", "outline": False}],
        "segments": [{"from": "A", "to": "C", "arrow": True}],
    }
    assert problems(data) == []

    data["polygons"][0]["fill"] = "czerwony"
    with pytest.raises(ValueError):
        problems(data)


def test_plane_figure_circles_and_dots_refer_to_its_points():
    data = {
        "type": "figura",
        "points": {"S": [0, 0], "A": [3, 0], "B": [0, 3]},
        "circles": [{"center": "S", "radius": 3}, {"center": "T", "radius": 1, "radius_y": 0.4}],
        "dots": ["S", "P"],
        "angles": [{"vertex": "S", "from": "A", "to": "B", "fill": True, "arcs": 2}],
    }

    assert problems(data) == ["nie ma punktu P", "nie ma punktu T"]


def test_bar_chart_needs_one_value_per_category():
    data = {
        "type": "diagram-slupkowy",
        "categories": ["1", "2", "3"],
        "charts": [{"title": "klasa IV A", "values": [1, 6, 3]}, {"values": [2, 9]}],
        "y_max": 8,
    }

    assert problems(data) == [
        "diagram: liczba słupków inna niż liczba kategorii",
        "diagram: słupek wyższy niż y_max",
    ]


def test_bar_chart_keeps_its_minor_grid_step():
    data = {
        "type": "diagram-slupkowy",
        "categories": ["tytan", "lit"],
        "charts": [{"values": [220, 20]}],
        "y_max": 250,
        "y_step": 50,
        "y_minor_step": 10,
    }

    assert figures_json({"content": FIGURE.validate_python(data)}) == {"content": data}
    assert problems(data) == []


def test_bar_chart_keeps_grouped_bars():
    data = {
        "type": "diagram-slupkowy",
        "categories": ["wtorek"],
        "charts": [{"title": "dostawa", "values": [100]}, {"title": "sprzedaż", "values": [85]}],
        "grouped": True,
    }

    assert figures_json({"content": FIGURE.validate_python(data)}) == {"content": data}


def test_pie_chart_keeps_its_json():
    data = {
        "type": "diagram-kolowy",
        "slices": [{"value": 42, "label": "42%", "legend": "mecze bez goli"}, {"value": 58}],
    }

    assert figures_json({"content": FIGURE.validate_python(data)}) == {"content": data}
    assert problems(data) == []


def test_table_rows_must_have_the_same_width():
    data = {
        "type": "tabela",
        "rows": [
            [{"text": "Kartkówki", "colspan": 3}, "Projekty"],
            ["$4$", "$4$", "$3$", "$2$"],
            ["$5$"],
        ],
        "header_rows": 1,
    }

    assert problems(data) == ["wiersze tabeli mają różną liczbę kolumn: 4, 4, 1"]

    data["rows"].pop()
    assert figures_json({"content": FIGURE.validate_python(data)}) == {"content": data}
    assert problems(data) == []


def test_grid_without_axes_does_not_need_zero():
    assert problems(plane(x=[1, 14], y=[1, 8], axes=False)) == []


def test_number_line_with_letters_and_dots():
    data = {
        "type": "os-liczbowa",
        "points": [{"at": 6.403, "label": "$\\sqrt{41}$"}],
        "marks": [{"at": -2, "label": "$k$"}, {"at": -1, "label": "$l$"}],
        "x_name": "",
    }

    assert figures_json({"content": FIGURE.validate_python(data)}) == {"content": data}
    assert problems(data) == []


def test_number_line_ticks_every_step_from_the_first_label():
    data = {
        "type": "os-liczbowa",
        "labels": [56, 83, 60],
        "points": [{"at": 47, "name": "$A$"}, {"at": 69.5, "name": "$B$"}],
        "step": 9,
    }

    assert problems(data) == ["liczba 60 nie leży na kresce (kreski co 9)"]


def test_horizontal_bar_chart_starts_at_y_min():
    data = {
        "type": "diagram-slupkowy",
        "categories": ["1", "2"],
        "charts": [{"values": [200, 195]}],
        "y_min": 196,
        "horizontal": True,
    }

    assert problems(data) == ["diagram: słupek niższy niż początek osi"]


def test_side_by_side_checks_each_figure_and_adds_formula_points():
    axis = {"type": "os-liczbowa", "labels": []}
    graph = {"kind": "wzor", "formula": "x", "from": 0, "to": 1}
    data = {"type": "obok", "figures": [axis, plane(graphs=[graph])], "captions": ["1."]}

    assert problems(data) == [
        "liczba podpisów inna niż liczba rysunków",
        "rysunek 1: oś bez podpisów, kropek i końców przedziałów",
    ]
    sent = figures_with_points({"content": data})["content"]["figures"][1]
    assert sent["graphs"][0]["points"][-1] == (1, 1)


def test_figures_text_names_the_place_of_every_drawing():
    table = {"type": "tabela", "rows": [["$4$", "$3$"]]}

    text = figures_text({"content": table, "A": table})

    assert "Rysunek do treści" in text and "Rysunek przy odpowiedzi A" in text
    assert '[["$4$", "$3$"]]' in text
    assert figures_text(None) == ""


def test_figures_text_hides_names_the_student_does_not_see():
    figure = {
        "type": "figura",
        "points": {"A": [0, 0], "p1": [4, 0], "m": [2, 0]},
        "names": ["A"],
        "segments": [{"from": "A", "to": "p1", "label": "m"}],
        "dots": ["m"],
    }

    shown = without_hidden_names(figure)

    assert shown["points"] == {"A": [0, 0], "bez podpisu 1": [4, 0], "bez podpisu 2": [2, 0]}
    assert shown["segments"] == [{"from": "A", "to": "bez podpisu 1", "label": "m"}]
    assert shown["dots"] == ["bez podpisu 2"]
    assert shown["names"] == ["A"]


def test_solid_hides_only_lowercase_names():
    solid = {
        "type": "bryla",
        "solid": "ostroslup",
        "names": ["p1", "B"],
        "points": {"P": {"midpoint": ["p1", "B"]}, "o": {"midpoint": ["p1", "B"]}},
    }

    shown = without_hidden_names(solid)

    assert shown["names"] == ["bez podpisu 1", "B"]
    assert list(shown["points"]) == ["P", "bez podpisu 2"]


def test_plane_figure_keeps_its_grid_and_text_size():
    data = {
        "content": {
            "type": "figura",
            "points": {"A": [0, 0]},
            "names": ["A"],
            "grid": {"from": [-1, -1], "to": [2.5, 2]},
            "texts": [{"text": "31", "at": [1, 1], "size": 4}],
        }
    }
    assert figures_with_points(data) == data
