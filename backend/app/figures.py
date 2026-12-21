import json
from functools import cache
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sympy import Symbol

from app.equivalence import Unreadable, read_expression

X = Symbol("x")

# Bez float liczba całkowita z JSON-a wracałaby do bazy jako 3.0.
Number = int | float
Point = tuple[Number, Number]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Interval(Strict):
    # Brak końca (null) to przedział do brzegu osi. "from" jest słowem kluczowym Pythona.
    from_: int | None = Field(default=None, alias="from")
    to: int | None = None
    from_closed: bool = False
    to_closed: bool = False


class NumberLinePoint(Strict):
    # Kropka na osi, także między kreskami, np. w miejscu pierwiastka; podpis pod osią,
    # nazwa (litera punktu) nad osią.
    at: Number
    label: str | None = None
    name: str | None = None


class NumberLineMark(Strict):
    # Podpis pod kreską zamiast liczby, np. litera oznaczająca nieznaną liczbę całkowitą.
    at: int
    label: str


class NumberLine(Strict):
    # Zakres osi wynika z podpisów, kropek i końców przedziałów, dlatego nie ma go w formacie.
    type: Literal["os-liczbowa"]
    # Kreski są co step, liczone od pierwszej podpisanej liczby, więc podpisy są całkowite.
    labels: list[int] = []
    intervals: list[Interval] = []
    points: list[NumberLinePoint] = []
    marks: list[NumberLineMark] = []
    # Pusta nazwa to oś bez litery przy grocie.
    x_name: str = "x"
    step: int = Field(default=1, gt=0)


class Text(Strict):
    # Tekst jak treść zadania: wzory w $...$. at to środek napisu.
    text: str
    at: Point
    # Ile razy większy od zwykłego napisu, np. data na kartce z kalendarza.
    size: Number = Field(default=1, gt=0)


# Wykres zadany punktami, przez które przechodzi: Gemini odczytuje je z kratki, a wzór liczy
# frontend. Prosta przechodzi przez 2 punkty, parabola przez 3.
class LinearGraph(Strict):
    kind: Literal["liniowa"]
    through: tuple[Point, Point]
    # Fragment wykresu: from i to ograniczają x; bez nich wykres do brzegu kratki.
    from_: Number | None = Field(default=None, alias="from")
    to: Number | None = None
    # Kółko na końcu fragmentu: true pełne (koniec należy do wykresu), false puste,
    # brak pola to brak kółka, np. tam, gdzie fragmenty się łączą.
    from_closed: bool | None = None
    to_closed: bool | None = None


class QuadraticGraph(Strict):
    kind: Literal["kwadratowa"]
    through: tuple[Point, Point, Point]
    from_: Number | None = Field(default=None, alias="from")
    to: Number | None = None
    from_closed: bool | None = None
    to_closed: bool | None = None


FORMULA_STEPS = 200


# Punkty łamanej, którą frontend rysuje wykres ze wzoru; frontend nie ma SymPy. Wzór czyta ta
# sama funkcja co odpowiedzi uczniów. Cache, bo te same wykresy liczą się przy każdym wysłaniu
# zadania do przeglądarki.
@cache
def formula_points(formula: str, start: Number, end: Number) -> tuple[Point, ...]:
    try:
        expr = read_expression(formula)
    except Unreadable:
        raise ValueError(f"nie da się odczytać wzoru {formula}") from None
    if expr.free_symbols - {X}:
        raise ValueError(f"wzór {formula} może zawierać tylko zmienną x")
    points = []
    for step in range(FORMULA_STEPS + 1):
        x = start + (end - start) * step / FORMULA_STEPS
        y = expr.subs(X, x).evalf()
        if not (y.is_real and y.is_finite):
            raise ValueError(f"wzór {formula} nie ma wartości dla x={x:g}, a ma być ciągły od from do to")
        points.append((round(x, 3), round(float(y), 3)))
    return tuple(points)


# Wykres zadany wzorem z treści zadania, np. "\\frac{12x-84}{x-8}" (LaTeX bez $ i bez "y=").
# Zawsze fragment od from do to, na którym funkcja jest ciągła. W bazie zostaje sam wzór,
# punkty dopisuje figures_with_points.
class FormulaGraph(Strict):
    kind: Literal["wzor"]
    formula: str
    from_: Number = Field(alias="from")
    to: Number
    from_closed: bool | None = None
    to_closed: bool | None = None

    # Błąd we wzorze wychodzi przy zapisie zadania, a nie dopiero u ucznia.
    @model_validator(mode="after")
    def check_formula(self):
        formula_points(self.formula, self.from_, self.to)
        return self


class Angle(Strict):
    # Łuk kąta o wierzchołku vertex między półprostymi w stronę punktów from i to.
    vertex: Point
    from_: Point = Field(alias="from")
    to: Point
    radius: Number = 1


class PlaneCircle(Strict):
    center: Point
    radius: Number = Field(gt=0)


class PlaneSegment(Strict):
    # Przerywany odcinek to np. asymptota; pogrubiony to np. łamana narysowana na kratce.
    from_: Point = Field(alias="from")
    to: Point
    dashed: bool = False
    bold: bool = False


class CoordinatePlane(Strict):
    type: Literal["uklad-wspolrzednych"]
    x: tuple[int, int]
    y: tuple[int, int]
    # Ile jednostek osi ma jedna kratka, np. 15 minut w poziomie i 20 km w pionie.
    x_step: int = Field(default=1, gt=0)
    y_step: int = Field(default=1, gt=0)
    grid: bool = True
    # Bez osi zostaje sama kratka z napisami, np. temperatury zapisane na kartce w kratkę.
    axes: bool = True
    # Nazwy osi, np. t i m przy masie zależnej od czasu.
    x_name: str = "x"
    y_name: str = "y"
    # Bez list podpisów: przy kratce podpisane są wszystkie liczby, bez kratki żadna.
    x_labels: list[int] | None = None
    y_labels: list[int] | None = None
    graphs: list[
        Annotated[LinearGraph | QuadraticGraph | FormulaGraph, Field(discriminator="kind")]
    ] = []
    circles: list[PlaneCircle] = []
    segments: list[PlaneSegment] = []
    points: list[Point] = []
    angles: list[Angle] = []
    texts: list[Text] = []


class Segment(Strict):
    from_: str = Field(alias="from")
    to: str
    dashed: bool = False
    label: str | None = None
    # Grot na końcu "to", np. od napisu do wskazywanego miejsca.
    arrow: bool = False
    # Pogrubiona krawędź, np. gdy zadanie mówi o sumie krawędzi zaznaczonych na rysunku.
    bold: bool = False


class Polygon(Strict):
    points: list[str]
    # true to kolor egzaminu; nazwane kolory są na tła, np. woda i plaża. "tlo" zakrywa to, co
    # pod spodem, np. wnętrze sześciokąta wpisanego w zacieniowane koło.
    fill: bool | Literal["niebieski", "zolty", "tlo"] = False
    dashed: bool = False
    # Bez obrysu wielokąt jest samym kolorowym tłem.
    outline: bool = True


class Dimension(Strict):
    # Strzałka wymiaru z podpisem, np. długość boku działki. Dłuższy, kilkuwierszowy opis
    # odcinka (np. na osi czasu) idzie do texts, a strzałka zostaje bez podpisu.
    from_: Point = Field(alias="from")
    to: Point
    label: str | None = None


class PlaneAngle(Strict):
    # Kąt przy wierzchołku vertex między odcinkami do punktów from i to, podanych nazwami.
    vertex: str
    from_: str = Field(alias="from")
    to: str
    label: str | None = None
    # Kąt prosty: łuk z kropką, jak w arkuszach CKE.
    right: bool = False
    # Zacieniowany wycinek pod łukiem.
    fill: bool = False
    # Dwa łuki oznaczają kąty równe, np. przy dwusiecznej.
    arcs: Literal[1, 2] = 1


class Circle(Strict):
    # Okrąg o środku w nazwanym punkcie; radius_y zamienia go w elipsę, np. podstawę walca.
    center: str
    radius: Number = Field(gt=0)
    radius_y: Number | None = Field(default=None, gt=0)
    dashed: bool = False
    # Górna połowa elipsy przerywana: niewidoczna tylna krawędź podstawy walca lub stożka.
    back_dashed: bool = False
    fill: bool = False


class PlaneGrid(Strict):
    # Kratka co 1 między dwoma rogami, gdy odległości odczytuje się z kratek.
    from_: Point = Field(alias="from")
    to: Point


class PlaneFigure(Strict):
    type: Literal["figura"]
    points: dict[str, Point]
    grid: PlaneGrid | None = None
    # Nazwy punktów wypisywane przy punktach; pozostałe punkty są tylko pomocnicze.
    names: list[str] = []
    polygons: list[Polygon] = []
    segments: list[Segment] = []
    dimensions: list[Dimension] = []
    angles: list[PlaneAngle] = []
    circles: list[Circle] = []
    # Punkty zaznaczone kropką, np. środek okręgu.
    dots: list[str] = []
    texts: list[Text] = []


class EdgeLabel(Strict):
    from_: str = Field(alias="from")
    to: str
    label: str


class SolidPoint(Strict):
    # Dodatkowy punkt bryły: środek podanych punktów albo punkt na okręgu podstawy walca,
    # stożka lub kuli pod kątem w stopniach (0 w prawo, 270 z przodu).
    midpoint: list[str] | None = Field(default=None, min_length=2)
    base: Number | None = None
    top: Number | None = None


class Solid(Strict):
    # Bryła opisana parametrami; frontend liczy z nich rzut ukośny jak w arkuszach CKE.
    type: Literal["bryla"]
    solid: Literal["prostopadloscian", "graniastoslup", "ostroslup", "walec", "stozek", "kula"]
    # Prostopadłościan: a to krawędź AB z przodu, b to głębokość AD, h to wysokość AE.
    # Graniastosłup i ostrosłup prawidłowy: n kątów podstawy, a krawędź podstawy, h wysokość.
    # Walec, stożek, kula: r promień, h wysokość.
    n: int | None = Field(default=None, ge=3)
    a: Number | None = Field(default=None, gt=0)
    b: Number | None = Field(default=None, gt=0)
    h: Number | None = Field(default=None, gt=0)
    r: Number | None = Field(default=None, gt=0)
    # Nazwy wierzchołków w kolejności opisanej przy solid_vertex_count. Nazwa z małej litery to
    # punkt pomocniczy bez podpisu, jak w figurach płaskich.
    names: list[str] = []
    points: dict[str, SolidPoint] = {}
    edge_labels: list[EdgeLabel] = []
    segments: list[Segment] = []
    polygons: list[Polygon] = []
    angles: list[PlaneAngle] = []
    dots: list[str] = []


class BarChartPanel(Strict):
    title: str | None = None
    values: list[Number] = Field(min_length=1)


class BarChart(Strict):
    # Kilka paneli ze wspólnymi kategoriami i osią stoi obok siebie, np. wyniki dwóch klas.
    type: Literal["diagram-slupkowy"]
    categories: list[str] = Field(min_length=1)
    charts: list[BarChartPanel] = Field(min_length=1)
    # Zamiast osobnych paneli słupki stoją obok siebie w jednym diagramie, a tytuły są legendą.
    grouped: bool = False
    x_label: str | None = None
    y_label: str | None = None
    # Bez y_max i y_step oś dobiera się do największej wartości.
    y_max: Number | None = Field(default=None, gt=0)
    y_step: Number | None = Field(default=None, gt=0)
    # Gęstsza siatka bez liczb, np. linie co 10 g przy liczbach co 50 g; bez niej części zadań
    # nie da się odczytać z rysunku.
    y_minor_step: Number | None = Field(default=None, gt=0)
    # Oś wartości może zaczynać się powyżej zera, np. wyniki skoku wzwyż od 196 cm.
    y_min: Number | None = None
    # Słupki poziome; kategorie od dołu do góry.
    horizontal: bool = False
    # Liczby nad słupkami, gdy są na rysunku w arkuszu.
    show_values: bool = False


class PieSlice(Strict):
    value: Number = Field(gt=0)
    # Napis na wycinku, np. "42%", i opis w legendzie.
    label: str | None = None
    legend: str | None = None


class PieChart(Strict):
    # Wycinki od góry zgodnie z ruchem wskazówek zegara, w kolejności z listy.
    type: Literal["diagram-kolowy"]
    title: str | None = None
    slices: list[PieSlice] = Field(min_length=2)


class TableCell(Strict):
    text: str
    # Komórka zajmująca kilka kolumn, np. nagłówek "Kartkówki" nad trzema ocenami.
    colspan: int = Field(default=1, ge=1)


class Table(Strict):
    # Tabela rysowana w HTML, bo KaTeX nie umie scalać komórek (\multicolumn).
    type: Literal["tabela"]
    # Komórka to sam tekst albo obiekt z colspan; tekst jak treść zadania, wzory w $...$.
    rows: list[list[str | TableCell]] = Field(min_length=1)
    # Pierwsze wiersze pogrubione jako nagłówek.
    header_rows: int = Field(default=0, ge=0)


# Rysunek, dla którego nie ma jeszcze grupy; czeka w bazie na uzupełnienie.
class UnknownFigure(Strict):
    type: Literal["nieznany"]


# Kilka rysunków obok siebie pod jedną treścią, np. "Diagram 1." i "Diagram 2." albo dwa rysunki
# tej samej bryły. Podpisy pod rysunkami w tej samej kolejności.
class SideBySide(Strict):
    type: Literal["obok"]
    figures: list["Figure"] = Field(min_length=2)
    captions: list[str] | None = None


Figure = Annotated[
    NumberLine
    | CoordinatePlane
    | PlaneFigure
    | Solid
    | BarChart
    | PieChart
    | Table
    | SideBySide
    | UnknownFigure,
    Field(discriminator="type"),
]
SideBySide.model_rebuild()


def figure_problems(figure: Figure) -> list[str]:
    if isinstance(figure, NumberLine):
        return number_line_problems(figure)
    if isinstance(figure, CoordinatePlane):
        return coordinate_plane_problems(figure)
    if isinstance(figure, PlaneFigure):
        return plane_figure_problems(figure)
    if isinstance(figure, Solid):
        return solid_problems(figure)
    if isinstance(figure, BarChart):
        return bar_chart_problems(figure)
    if isinstance(figure, Table):
        return table_problems(figure)
    if isinstance(figure, SideBySide):
        return side_by_side_problems(figure)
    return []


def side_by_side_problems(figure: SideBySide) -> list[str]:
    problems = []
    if figure.captions is not None and len(figure.captions) != len(figure.figures):
        problems.append("liczba podpisów inna niż liczba rysunków")
    for index, inner in enumerate(figure.figures, start=1):
        problems += [f"rysunek {index}: {problem}" for problem in figure_problems(inner)]
    return problems


def number_line_problems(figure: NumberLine) -> list[str]:
    problems = []
    numbers = list(figure.labels) + [point.at for point in figure.points]
    numbers += [mark.at for mark in figure.marks]
    for interval in figure.intervals:
        ends = [end for end in (interval.from_, interval.to) if end is not None]
        numbers += ends
        if len(ends) == 2 and ends[0] >= ends[1]:
            problems.append(
                f"przedział od {ends[0]} do {ends[1]}: początek nie jest przed końcem"
            )
    if not numbers:
        problems.append("oś bez podpisów, kropek i końców przedziałów")
    on_ticks = list(figure.labels) + [mark.at for mark in figure.marks]
    if on_ticks:
        origin = on_ticks[0]
        for value in on_ticks:
            if (value - origin) % figure.step:
                problems.append(f"liczba {value} nie leży na kresce (kreski co {figure.step})")
    return problems


def coordinate_plane_problems(figure: CoordinatePlane) -> list[str]:
    problems = []
    for axis, (low, high) in (("x", figure.x), ("y", figure.y)):
        # Osie układu leżą na zerze, więc zero musi być w zakresie.
        if low >= high:
            problems.append(f"zakres {axis} od {low} do {high}: początek nie jest przed końcem")
        elif figure.axes and not low <= 0 <= high:
            problems.append(f"zakres {axis} od {low} do {high} musi zawierać 0")
        labels = getattr(figure, f"{axis}_labels") or []
        problems += [
            f"podpis {label} poza osią {axis}" for label in labels if not low <= label <= high
        ]
    for graph in figure.graphs:
        if isinstance(graph, FormulaGraph):
            if graph.from_ >= graph.to:
                problems.append(
                    f"wykres {graph.formula} od {graph.from_} do {graph.to}: początek nie jest przed końcem"
                )
            continue
        xs = [point[0] for point in graph.through]
        through = ", ".join(f"({x}, {y})" for x, y in graph.through)
        if len(set(xs)) < len(xs):
            problems.append(f"wykres przez punkty {through}: dwa punkty mają ten sam x")
        elif graph.kind == "kwadratowa" and collinear(*graph.through):
            problems.append(f"parabola przez punkty {through}: punkty leżą na prostej")
        if graph.from_ is not None and graph.to is not None and graph.from_ >= graph.to:
            problems.append(
                f"wykres od {graph.from_} do {graph.to}: początek nie jest przed końcem"
            )
        if graph.from_closed is not None and graph.from_ is None:
            problems.append(f"wykres przez punkty {through}: kółko from_closed bez from")
        if graph.to_closed is not None and graph.to is None:
            problems.append(f"wykres przez punkty {through}: kółko to_closed bez to")
    for angle in figure.angles:
        if angle.from_ == angle.vertex or angle.to == angle.vertex:
            problems.append("ramię kąta zaczyna się i kończy w wierzchołku")
    return problems + graph_end_problems(figure)


# Koniec fragmentu wykresu z kółkiem. Wartość liczona z tych samych punktów, przez które
# frontend rysuje wykres.
def graph_ends(graph) -> list[tuple[Point, bool]]:
    if isinstance(graph, FormulaGraph):
        points = formula_points(graph.formula, graph.from_, graph.to)
        ends = [(points[0], graph.from_closed), (points[-1], graph.to_closed)]
    else:
        ends = [
            ((x, value_at(graph.through, x)), closed)
            for x, closed in ((graph.from_, graph.from_closed), (graph.to, graph.to_closed))
            if x is not None
        ]
    return [(point, closed) for point, closed in ends if closed is not None]


def value_at(through, x: Number) -> float:
    # Wielomian Lagrange'a przez dwa punkty (prosta) albo trzy (parabola).
    total = 0.0
    for i, (xi, yi) in enumerate(through):
        term = yi
        for j, (xj, _) in enumerate(through):
            if j != i:
                term *= (x - xj) / (xi - xj)
        total += term
    return total


# Kółka pilnują, czy koniec należy do wykresu; przy liczbach wariantu łatwo o dwa błędy,
# których nie widać w treści ani w kluczu. Puste kółko narysowane na pełnym zakrywa je, więc
# z rysunku wartość funkcji w tym punkcie znika (maj 2026 zad. 12, wariant bez skoku). Koniec
# poza kratką ucina kawałek wykresu, z którego uczeń miał odczytać wynik.
def graph_end_problems(figure: CoordinatePlane) -> list[str]:
    try:
        ends = [end for graph in figure.graphs for end in graph_ends(graph)]
    except (ValueError, ZeroDivisionError):
        return []
    problems = []
    for (x, y), closed in ends:
        if not (figure.x[0] <= x <= figure.x[1] and figure.y[0] <= y <= figure.y[1]):
            problems.append(f"koniec wykresu ({x:g}, {y:g}) poza kratką")
    for index, ((x, y), closed) in enumerate(ends):
        for (other_x, other_y), other_closed in ends[index + 1 :]:
            if closed != other_closed and abs(x - other_x) < 1e-6 and abs(y - other_y) < 1e-6:
                problems.append(f"puste i pełne kółko w tym samym punkcie ({x:g}, {y:g})")
    return problems


def collinear(a: Point, b: Point, c: Point) -> bool:
    return abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) < 1e-9


def plane_figure_problems(figure: PlaneFigure) -> list[str]:
    used = set(figure.names)
    for polygon in figure.polygons:
        used.update(polygon.points)
    for segment in figure.segments:
        used.update((segment.from_, segment.to))
    for angle in figure.angles:
        used.update((angle.vertex, angle.from_, angle.to))
    used.update(circle.center for circle in figure.circles)
    used.update(figure.dots)
    problems = [f"nie ma punktu {name}" for name in sorted(used - figure.points.keys())]
    problems += [
        f"wielokąt {''.join(polygon.points)} ma mniej niż 3 punkty"
        for polygon in figure.polygons
        if len(polygon.points) < 3
    ]
    return problems


def bar_chart_problems(figure: BarChart) -> list[str]:
    problems = []
    for panel in figure.charts:
        name = f"diagram {panel.title}" if panel.title else "diagram"
        if len(panel.values) != len(figure.categories):
            problems.append(f"{name}: liczba słupków inna niż liczba kategorii")
        low = figure.y_min or 0
        if any(value < low for value in panel.values):
            problems.append(f"{name}: słupek niższy niż początek osi")
        if figure.y_max is not None and max(panel.values) > figure.y_max:
            problems.append(f"{name}: słupek wyższy niż y_max")
    return problems


def cell_span(cell: str | TableCell) -> int:
    return cell.colspan if isinstance(cell, TableCell) else 1


def table_problems(figure: Table) -> list[str]:
    widths = [sum(cell_span(cell) for cell in row) for row in figure.rows]
    problems = []
    if len(set(widths)) > 1:
        problems.append(f"wiersze tabeli mają różną liczbę kolumn: {', '.join(map(str, widths))}")
    if figure.header_rows > len(figure.rows):
        problems.append("więcej wierszy nagłówka niż wierszy tabeli")
    return problems


SOLID_PARAMETERS = {
    "prostopadloscian": ("a", "b", "h"),
    "graniastoslup": ("n", "a", "h"),
    "ostroslup": ("n", "a", "h"),
    "walec": ("r", "h"),
    "stozek": ("r", "h"),
    "kula": ("r",),
}
ROUND_SOLIDS = {"walec", "stozek", "kula"}


# Kolejność wierzchołków w names: podstawa od lewego przedniego przeciwnie do ruchu wskazówek
# zegara (patrząc z góry), potem wierzchołki nad nimi albo wierzchołek ostrosłupa. Walec: środek
# dolnej i górnej podstawy; stożek: środek podstawy i wierzchołek; kula: środek.
def solid_vertex_count(figure: Solid) -> int:
    if figure.solid == "prostopadloscian":
        return 8
    if figure.solid == "graniastoslup":
        return 2 * (figure.n or 0)
    if figure.solid == "ostroslup":
        return (figure.n or 0) + 1
    return {"walec": 2, "stozek": 2, "kula": 1}[figure.solid]


def solid_edges(figure: Solid) -> set[frozenset[int]]:
    if figure.solid in ROUND_SOLIDS:
        return set()
    n = 4 if figure.solid == "prostopadloscian" else figure.n or 0
    edges = {frozenset((i, (i + 1) % n)) for i in range(n)}
    if figure.solid == "ostroslup":
        return edges | {frozenset((i, n)) for i in range(n)}
    return edges | {frozenset((n + i, n + (i + 1) % n)) for i in range(n)} | {
        frozenset((i, n + i)) for i in range(n)
    }


def solid_problems(figure: Solid) -> list[str]:
    problems = [
        f"brakuje parametru {name}"
        for name in SOLID_PARAMETERS[figure.solid]
        if getattr(figure, name) is None
    ]
    if problems:
        return problems
    count = solid_vertex_count(figure)
    if figure.names and len(figure.names) != count:
        problems.append(f"bryła ma {count} wierzchołków w names, a nazw jest {len(figure.names)}")

    known = {name for name in figure.names if name} | set(figure.points)
    used = set(figure.dots)
    for name, point in figure.points.items():
        given = [point.midpoint is not None, point.base is not None, point.top is not None]
        if sum(given) != 1:
            problems.append(f"punkt {name}: podaj dokładnie jedno z midpoint, base, top")
        if (point.base is not None or point.top is not None) and figure.solid not in ROUND_SOLIDS:
            problems.append(f"punkt {name}: base i top są tylko dla walca, stożka i kuli")
        if point.top is not None and figure.solid != "walec":
            problems.append(f"punkt {name}: top jest tylko dla walca")
        used.update(point.midpoint or [])
    for segment in figure.segments:
        used.update((segment.from_, segment.to))
    for polygon in figure.polygons:
        used.update(polygon.points)
    for angle in figure.angles:
        used.update((angle.vertex, angle.from_, angle.to))
    problems += [f"nie ma punktu {name}" for name in sorted(used - known)]

    index = {name: i for i, name in enumerate(figure.names) if name}
    edges = solid_edges(figure)
    for edge in figure.edge_labels:
        pair = {index.get(edge.from_), index.get(edge.to)}
        if None in pair or frozenset(pair) not in edges:
            problems.append(f"{edge.from_}{edge.to} nie jest krawędzią bryły; podpisz go w segments")
    return problems


# Napisy na rysunku, żeby sprawdzić w nich LaTeX tak samo jak w treści zadania.
def figure_texts(figure: Figure) -> list[str]:
    texts = [text.text for text in getattr(figure, "texts", [])]
    if isinstance(figure, PlaneFigure):
        texts += [segment.label for segment in figure.segments if segment.label]
        texts += [dimension.label for dimension in figure.dimensions if dimension.label]
        texts += [angle.label for angle in figure.angles if angle.label]
    if isinstance(figure, Solid):
        texts += [edge.label for edge in figure.edge_labels]
        texts += [segment.label for segment in figure.segments if segment.label]
        texts += [angle.label for angle in figure.angles if angle.label]
    if isinstance(figure, NumberLine):
        texts += [point.label for point in figure.points if point.label]
        texts += [point.name for point in figure.points if point.name]
        texts += [mark.label for mark in figure.marks]
    if isinstance(figure, SideBySide):
        texts += figure.captions or []
        for inner in figure.figures:
            texts += figure_texts(inner)
    if isinstance(figure, Table):
        texts += [cell.text if isinstance(cell, TableCell) else cell for row in figure.rows for cell in row]
    return texts


# Zapis do bazy w tej postaci, w jakiej przyszedł: bez dopisywania pól z wartościami domyślnymi.
def figures_json(figures: dict[str, Figure] | None) -> dict | None:
    if not figures:
        return None
    return {
        place: figure.model_dump(mode="json", by_alias=True, exclude_unset=True)
        for place, figure in figures.items()
    }


FIGURE_INSTRUCTIONS = """Rysunek z zadania, zapisany jako dane, z których aplikacja go rysuje. Uczeń widzi gotowy rysunek: mów o nim tak, jakbyś go widział, i nie wspominaj o danych ani o nazwach pól. W figurach i bryłach współrzędne i wymiary służą tylko do narysowania i mogą nie zachowywać skali, więc długości i miary kątów bierz wyłącznie z treści zadania i z podpisów na rysunku. To samo dotyczy położenia: że punkt leży w środku odcinka albo że odcinki są równe, mów tylko wtedy, gdy wynika to z treści zadania albo z oznaczeń. Punkty „bez podpisu” nie mają na rysunku nazwy, więc opisuj je słowami, np. „wierzchołek podstawy”."""


# Punkty pomocnicze nie mają na rysunku podpisu. Model mimo zakazu używał ich nazw w rozmowie,
# a uczeń nie wiedział, o którym punkcie mowa, więc w danych dla modelu nazw nie ma.
def without_hidden_names(figure: dict) -> dict:
    if figure["type"] == "obok":
        return figure | {"figures": [without_hidden_names(inner) for inner in figure["figures"]]}
    if figure["type"] not in ("figura", "bryla"):
        return figure
    names = figure.get("names", [])
    if figure["type"] == "figura":
        hidden = [name for name in figure["points"] if name not in names]
    else:
        hidden = [name for name in [*names, *figure.get("points", {})] if name[0].islower()]
    new = {name: f"bez podpisu {number}" for number, name in enumerate(hidden, 1)}

    def renamed(value, key=None):
        if isinstance(value, dict):
            return {new.get(name, name) if key == "points" else name: renamed(inner, name)
                    for name, inner in value.items()}
        if isinstance(value, list):
            return [renamed(inner) for inner in value]
        if isinstance(value, str) and key not in ("label", "text", "type", "solid"):
            return new.get(value, value)
        return value

    return renamed(figure)


# Rysunki zadania jako tekst dla modelu. Dane są dokładniejsze niż obraz: liczb z tabeli
# i punktów wykresu model nie musi odczytywać.
def figures_text(figures: dict | None) -> str:
    if not figures:
        return ""
    lines = [FIGURE_INSTRUCTIONS]
    for place, figure in figures.items():
        title = "Rysunek do treści" if place == "content" else f"Rysunek przy odpowiedzi {place}"
        lines.append(f"{title}: {json.dumps(without_hidden_names(figure), ensure_ascii=False)}")
    return "\n\n" + "\n".join(lines)


# Rysunki z bazy w postaci dla przeglądarki: wykres ze wzoru dostaje łamaną do narysowania.
def figures_with_points(figures: dict | None) -> dict | None:
    if not figures:
        return figures
    return {place: figure_with_points(figure) for place, figure in figures.items()}


def figure_with_points(figure: dict) -> dict:
    if figure["type"] == "obok":
        return figure | {"figures": [figure_with_points(inner) for inner in figure["figures"]]}
    if figure["type"] != "uklad-wspolrzednych" or "graphs" not in figure:
        return figure
    graphs = [
        graph | {"points": formula_points(graph["formula"], graph["from"], graph["to"])}
        if graph["kind"] == "wzor"
        else graph
        for graph in figure["graphs"]
    ]
    return figure | {"graphs": graphs}
