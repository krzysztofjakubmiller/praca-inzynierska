import re
from math import gcd, lcm

from sympy import (
    Abs,
    Add,
    EmptySet,
    Expr,
    FiniteSet,
    Ge,
    Gt,
    Interval,
    Le,
    Lt,
    Mul,
    Pow,
    Rational,
    S,
    Symbol,
    Union,
    default_sort_key,
    latex,
    nan,
    oo,
    pi,
    postorder_traversal,
    root,
    simplify,
    solveset,
    sqrt,
    zoo,
)
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    rationalize,
    standard_transformations,
)

KINDS = ("liczba", "wartosci", "przedzial", "punkt", "punkty", "serie", "rownanie", "wyrazenie")

MAX_LENGTH = 200
# 9^(9^9) liczyłby się w nieskończoność, a na maturze wykładniki są małe.
MAX_EXPONENT = 100
# Największy stopień, liczba cyfr i liczba różnych liter w jednym wyrażeniu. Odpowiedzi na maturze
# są dużo mniejsze, a dla większych sympy potrafi liczyć minutami.
MAX_DEGREE = 10
MAX_DIGITS = 1000
MAX_LETTERS = 3

# rationalize: 1.2 staje się 6/5, więc porównanie jest dokładne, bez błędów zaokrągleń.
TRANSFORMATIONS = standard_transformations + (implicit_multiplication_application, rationalize)
# Do podglądu bez rationalize, żeby 5,1 zostało 5,1, a nie \frac{51}{10}.
TYPED_TRANSFORMATIONS = standard_transformations + (implicit_multiplication_application,)


def school_root(value: Expr, degree: Expr) -> Expr:
    # Inaczej niż sqrt, root liczy się od razu, więc wielkie potęgi trzeba odrzucić już tutaj.
    value, degree = checked_doit(value), checked_doit(degree)
    # W szkole pierwiastek trzeciego stopnia z -8 to -2, a SymPy daje liczbę zespoloną.
    if value.is_negative and degree.is_odd:
        return -root(-value, degree)
    return root(value, degree)


# Każda litera to zwykła zmienna. Bez tego E, I, N, S, O znaczyłyby w SymPy coś innego.
NAMES = {letter: Symbol(letter) for letter in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"}
NAMES |= {"sqrt": sqrt, "root": school_root, "pi": pi, "oo": oo, "abs": Abs}
FUNCTIONS = {"sqrt", "root", "pi", "oo", "abs"}
# Abs liczy się nawet przy evaluate=False: |-3| dałoby w podglądzie 3, a |m^2-m-2| zmieniłoby
# kolejność na |2+m-m^2|. Tak samo \sqrt[3]{-8} zamieniłoby się w 2\sqrt[3]{-1}.
TYPED_NAMES = NAMES | {
    "abs": lambda value: Abs(value, evaluate=False),
    "root": lambda value, degree: root(value, degree, evaluate=False),
}

# parse_expr w środku używa eval, więc przepuszcza tylko cyfry, litery, działania i nawiasy.
# Bez podkreślników i cudzysłowów nie da się dojść do niczego w Pythonie.
SAFE_TEXT = re.compile(r"[0-9A-Za-z+\-*/(),.\s]+")
# Kropka tylko w ułamku dziesiętnym (0.5, .5). Po literze albo nawiasie, albo bez cyfry za nią,
# wywołałaby metodę wewnątrz eval, np. pi.n(9999999) liczy miliony cyfr pi.
METHOD_DOT = re.compile(r"(?<=[A-Za-z)\]])\.|\.(?!\d)")

REPLACEMENTS = [
    ("^\\circ", ""),
    ("^{\\circ}", ""),
    ("°", ""),
    ("\\left", ""),
    ("\\right", ""),
    ("\\lvert", "|"),
    ("\\rvert", "|"),
    ("\\vert", "|"),
    ("\\dfrac", "\\frac"),
    ("\\tfrac", "\\frac"),
    ("{,}", "."),
    ("\\cdot", "*"),
    ("\\times", "*"),
    ("\\div", "/"),
    ("\\pi", "pi"),
    ("\\infty", "oo"),
    ("\\,", " "),
    ("\\;", " "),
    ("\\ ", " "),
    ("\\!", ""),
    ("−", "-"),
    ("·", "*"),
    ("×", "*"),
    ("÷", "/"),
    (":", "/"),
    ("π", "pi"),
    ("∞", "oo"),
    ("√", "sqrt"),
]

# Nazwa przed wynikiem, np. "x=", "V=", "x_1=", "x2=", "|BC|=", "P(A)=", także granica
# "\lim_{n\to\infty}a_n=". Pomijana przy liczbach i punktach.
NAME_PREFIX = re.compile(
    r"^\s*(?:\|[A-Za-z]{1,3}\||[A-Za-z]\([^()=]*\)|[A-Za-z](?:_?\{?\w*\}?)?"
    r"|\\lim\s*_\s*\{[^{}]*\}[^=]*)\s*=\s*"
)
# Wzór funkcji przed wyrażeniem, np. "f(x)=". Samo "x=" zostaje, bo to nie jest wyrażenie.
FUNCTION_PREFIX = re.compile(r"^\s*[A-Za-z]\([^()=]*\)\s*=\s*")
# Słowo po odstępie na końcu liczby, np. "400 klientów". Znane jednostki są niżej.
UNIT = re.compile(r"\s+[^\W\d_]+(?:\s*\^?[23²³])?\.?\s*$")
# Wymiar to potęgi długości, masy, czasu i pieniędzy, np. km/h to (1, 0, -1, 0), a mnożnik
# przelicza na metry, gramy, sekundy i złote. Dzięki temu 0,0028 m^2 to to samo co 28 cm^2.
UNITS = {
    "mm": ((1, 0, 0, 0), Rational(1, 1000)),
    "cm": ((1, 0, 0, 0), Rational(1, 100)),
    "dm": ((1, 0, 0, 0), Rational(1, 10)),
    "m": ((1, 0, 0, 0), S.One),
    "km": ((1, 0, 0, 0), S(1000)),
    "ml": ((3, 0, 0, 0), Rational(1, 10**6)),
    "l": ((3, 0, 0, 0), Rational(1, 1000)),
    "mg": ((0, 1, 0, 0), Rational(1, 1000)),
    "g": ((0, 1, 0, 0), S.One),
    "dag": ((0, 1, 0, 0), S(10)),
    "kg": ((0, 1, 0, 0), S(1000)),
    "s": ((0, 0, 1, 0), S.One),
    "min": ((0, 0, 1, 0), S(60)),
    "h": ((0, 0, 1, 0), S(3600)),
    "zł": ((0, 0, 0, 1), S.One),
    "gr": ((0, 0, 0, 1), Rational(1, 100)),
}
# Jednostka na końcu liczby, także bez odstępu, bo edytor wzorów go usuwa: "12cm^2", "57km/h",
# "57\frac{km}{h}". Słowo przyklejone do litery albo do \ to część nazwy, np. \infty.
UNIT_AT_END = re.compile(
    r"(?<![A-Za-ząćęłńóśźż\\])"
    r"(?:\\frac\{\s*(?P<top>[a-zł]+)\s*\}\{\s*(?P<bottom>[a-z]+)\s*\}"
    r"|(?P<name>[a-zł]+)\s*(?:\^\s*\{?\s*(?P<power>[23])\s*\}?|(?P<sup>[²³]))?"
    r"(?:\s*/\s*(?P<per>[a-z]+))?)\s*\.?\s*$"
)
# Procent jak jednostka: przy pytaniu "o ile procent" wynik 25% i 25 to ta sama odpowiedź.
PERCENT = re.compile(r"\s*\\?%\s*$")
TEXT = re.compile(r"\\(?:text|mathrm)\{([^}]*)\}")
# Liczba mieszana: 1\frac{4}{5} to 1 i 4/5, a nie 1 razy 4/5.
MIXED_NUMBER = re.compile(r"(?<![\w.,^}])(\d+)\s*\\frac\s*(?:\{(\d+)\}|(\d))\s*(?:\{(\d+)\}|(\d))")
# Kilka wartości po słowach albo po przecinku z odstępem. Przecinek bez odstępu to część dziesiętna.
WORD_SEPARATOR = re.compile(r"\s+(?:lub|i|oraz)\s+|,\s+")


class Unreadable(Exception):
    pass


# Przedział od większej liczby do mniejszej, np. (4; 2). Matematycznie to zbiór pusty, ale
# uczeń prawie na pewno pomylił kolejność, więc podgląd mówi mu o tym zamiast pokazać ∅.
class ReversedInterval(Unreadable):
    pass


def argument(text: str, start: int) -> tuple[str, int]:
    while start < len(text) and text[start] == " ":
        start += 1
    if start >= len(text):
        raise Unreadable
    # \frac12 bez klamer to w LaTeX-u \frac{1}{2}.
    if text[start] != "{":
        return text[start], start + 1
    depth = 0
    for end in range(start, len(text)):
        if text[end] == "{":
            depth += 1
        elif text[end] == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1 : end], end + 1
    raise Unreadable


def latex_to_plain(text: str) -> str:
    plain = []
    i = 0
    while i < len(text):
        if text.startswith("\\frac", i):
            numerator, i = argument(text, i + len("\\frac"))
            denominator, i = argument(text, i)
            plain.append(f"(({latex_to_plain(numerator)})/({latex_to_plain(denominator)}))")
        elif text.startswith("\\sqrt", i):
            i += len("\\sqrt")
            degree = None
            if text.startswith("[", i):
                end = text.find("]", i)
                if end == -1:
                    raise Unreadable
                degree, i = text[i + 1 : end], end + 1
            radicand, i = argument(text, i)
            if degree is None:
                plain.append(f"sqrt({latex_to_plain(radicand)})")
            else:
                plain.append(f"root({latex_to_plain(radicand)}, {latex_to_plain(degree)})")
        elif text[i] == "{":
            plain.append("(")
            i += 1
        elif text[i] == "}":
            plain.append(")")
            i += 1
        else:
            plain.append(text[i])
            i += 1
    return "".join(plain)


def absolute_values(text: str) -> str:
    # Ta sama kreska otwiera i zamyka |...|. Otwiera na początku, po działaniu albo nawiasie,
    # a poza wartością bezwzględną wszędzie, więc 2|x| to 2 razy |x|. Inaczej zamyka.
    plain = []
    depth = 0
    for char in text:
        if char != "|":
            plain.append(char)
            continue
        before = "".join(plain).rstrip()
        if depth == 0 or not before or before[-1] in "+-*/(":
            plain.append("abs(")
            depth += 1
        else:
            plain.append(")")
            depth -= 1
    if depth:
        raise Unreadable
    return "".join(plain)


def split_letters(match: re.Match) -> str:
    # Znane nazwy zostają w całości, reszta to pojedyncze zmienne: "xsqrt" z "x√2" to x razy
    # sqrt, a nie x, s, q, r, t.
    return " ".join(re.findall(r"sqrt|root|abs|pi|oo|[A-Za-z]", match.group()))


def parse_unevaluated(text: str, names: dict, transformations=TRANSFORMATIONS):
    try:
        return parse_expr(text, local_dict=names, transformations=transformations, evaluate=False)
    # Tekst może być dowolny, a parse_expr przy złym zapisie rzuca wyjątki różnych typów.
    except Exception as error:
        raise Unreadable from error


# Stopień po wymnożeniu nawiasów. Suma pierwiastków też się rozrasta przy potęgowaniu, więc liczy
# się jak litera.
def degree(expr) -> float:
    if isinstance(expr, Symbol):
        return 1
    parts = [degree(part) for part in expr.args]
    if isinstance(expr, Mul):
        return sum(parts)
    if isinstance(expr, Pow):
        exponent = expr.exp.doit()
        return parts[0] * max(1, abs(complex(exponent))) if exponent.is_number else max(parts)
    if isinstance(expr, Add) and not expr.doit().is_Rational:
        return max(1, *parts)
    return max(parts, default=0)


def digits(expr) -> int:
    return max((len(str(max(abs(n.p), n.q))) for n in expr.atoms(Rational)), default=1)


def checked_doit(expr):
    try:
        # Od najgłębszej potęgi, żeby wieża 9^(9^(9^9)) odpadła, zanim cokolwiek się policzy.
        for node in postorder_traversal(expr):
            if isinstance(node, Pow):
                exponent = node.exp.doit()
                if exponent.is_number:
                    size = abs(complex(exponent))
                    if size > MAX_EXPONENT or size * digits(node.base.doit()) > MAX_DIGITS:
                        raise Unreadable
        if degree(expr) > MAX_DEGREE or len(expr.free_symbols) > MAX_LETTERS:
            raise Unreadable
        return expr.doit()
    except Unreadable:
        raise
    except Exception as error:
        raise Unreadable from error


def parse_safely(text: str, names: dict):
    return checked_doit(parse_unevaluated(text, names))


def improper_fraction(match: re.Match) -> str:
    whole, numerator, denominator = (int(part) for part in match.groups() if part)
    return f"\\frac{{{whole * denominator + numerator}}}{{{denominator}}}"


def plain_text(text: str) -> str:
    for old, new in REPLACEMENTS:
        text = text.replace(old, new)
    text = MIXED_NUMBER.sub(improper_fraction, text)
    # Przecinki przed zamianą LaTeX-a, bo root(8, 3) dostaje w niej własny przecinek.
    text = latex_to_plain(text.replace(",", ".")).replace("^", "**")
    # Odstęp między cyframi to separator tysięcy: "10 000" to dziesięć tysięcy, a nie 10 razy 0.
    text = re.sub(r"(?<=\d)\s+(?=\d)", "", text)
    text = absolute_values(text)
    if not text.strip() or len(text) > MAX_LENGTH or not SAFE_TEXT.fullmatch(text):
        raise Unreadable
    if METHOD_DOT.search(text):
        raise Unreadable
    # "xy" to x razy y, a "2x" i "x2" to mnożenie, a nie jedna nazwa.
    text = re.sub(r"[A-Za-z]+", split_letters, text)
    return re.sub(r"(?<=[A-Za-z])(?=\d)|(?<=\d)(?=[A-Za-z])", " ", text)


def read_expression(text: str) -> Expr:
    expr = parse_safely(plain_text(text), NAMES)
    if not isinstance(expr, Expr) or expr.has(zoo, nan):
        raise Unreadable
    return expr


def known_unit(match: re.Match) -> tuple | None:
    top = match["top"] or match["name"]
    bottom = match["bottom"] or match["per"]
    if top not in UNITS or (bottom and bottom not in UNITS):
        return None
    power = int(match["power"] or {"²": 2, "³": 3}.get(match["sup"], 1))
    dimension, factor = UNITS[top]
    dimension, factor = tuple(d * power for d in dimension), factor**power
    if bottom:
        dimension = tuple(d - e for d, e in zip(dimension, UNITS[bottom][0]))
        factor /= UNITS[bottom][1]
    shown = f"\\ \\text{{{top}/{bottom}}}" if bottom else f"\\ \\text{{{top}}}"
    if power > 1:
        shown += f"^{{{power}}}"
    return dimension, factor, shown


# Liczba bez nazwy, procentu i jednostki oraz sama jednostka (wymiar, mnożnik, zapis do
# podglądu) albo None.
def split_unit(text: str) -> tuple[str, tuple | None]:
    text = PERCENT.sub("", NAME_PREFIX.sub("", text, count=1))
    match = UNIT_AT_END.search(text)
    unit = known_unit(match) if match else None
    if unit:
        return text[: match.start()], unit
    word = UNIT.search(text)
    # "2 pi" to liczba, a nie 2 z jednostką "pi".
    if word and word.group().strip(" .") not in FUNCTIONS:
        text = text[: word.start()]
    return text, None


def number_text(text: str) -> str:
    return split_unit(text)[0]


def read_number(text: str) -> Expr:
    number = read_expression(number_text(text))
    if number.free_symbols:
        raise Unreadable
    return number


def blocks(text: str) -> list[str]:
    # "$x=-3$, $x=1$" to dwie wartości, bez względu na tekst między nimi.
    found = re.findall(r"\$(.+?)\$", text)
    return found if found else [text]


def values(text: str) -> list[str]:
    found = blocks(text)
    if len(found) > 1:
        return found
    text = found[0]
    if ";" in text:
        return text.split(";")
    return WORD_SEPARATOR.split(text)


def read_values(text: str) -> set:
    return {read_number(value) for value in values(text)}


def read_point(text: str) -> tuple:
    # Klawiatura wzorów wpisuje nawiasy dopasowane do wysokości ułamka.
    found = blocks(text.replace("\\left", "").replace("\\right", ""))
    if len(found) > 1:
        coordinates = found
    else:
        text = NAME_PREFIX.sub("", found[0], count=1).strip()
        if text.startswith("(") and text.endswith(")"):
            inner = text[1:-1]
            coordinates = inner.split(";") if ";" in inner else inner.split(",")
        else:
            coordinates = values(text)
    if len(coordinates) < 2:
        raise Unreadable
    return tuple(read_number(coordinate) for coordinate in coordinates)


# Między punktami wolno pisać tylko przecinek, średnik, słowo i nazwę punktu, np. "C_1=".
BETWEEN_POINTS = re.compile(r"(?:[\s,;]|lub|oraz|i|[A-Za-z](?:_?\{?\w*\}?)?\s*=)*")


def read_points(text: str) -> list[tuple]:
    # Punkty to nawiasy najwyższego poziomu. Przecinek i średnik dzielą też współrzędne,
    # więc tekstu nie da się po prostu rozciąć jak przy wartościach.
    text = text.replace("$", " ").replace("\\left", "").replace("\\right", "")
    points = []
    between = []
    depth = start = 0
    for index, char in enumerate(text):
        if char == "(":
            if depth == 0:
                start = index
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                raise Unreadable
            if depth == 0:
                points.append(read_point(text[start : index + 1]))
        elif depth == 0:
            between.append(char)
    if depth or not points or not BETWEEN_POINTS.fullmatch("".join(between)):
        raise Unreadable
    return points


SET_REPLACEMENTS = [
    # Przed \le, bo inaczej \left zamieniłoby się w "<=ft".
    ("\\left", ""),
    ("\\right", ""),
    ("\\mathbb{R}", "R"),
    ("ℝ", "R"),
    ("\\emptyset", "∅"),
    ("\\varnothing", "∅"),
    ("\\cup", " U "),
    ("∪", " U "),
    ("\\setminus", "∖"),
    ("\\backslash", "∖"),
    ("\\langle", "["),
    ("⟨", "["),
    ("\\rangle", "]"),
    ("⟩", "]"),
    ("\\{", "{"),
    ("\\}", "}"),
    ("\\leqslant", "<="),
    ("\\geqslant", ">="),
    ("\\leq", "<="),
    ("\\geq", ">="),
    ("\\le", "<="),
    ("\\ge", ">="),
    ("≤", "<="),
    ("≥", ">="),
    ("$", ""),
]
INTERVAL = re.compile(r"([\[(])(.+)([\])])")
INEQUALITY = re.compile(r"(<=|>=|<|>)")
RELATIONS = {"<": Lt, ">": Gt, "<=": Le, ">=": Ge}


def read_inequality(text: str):
    # "x>2" albo "-3<x<1": każda para sąsiednich stron to jedna nierówność, a wynik to część wspólna.
    parts = INEQUALITY.split(text)
    sides = [read_expression(side) for side in parts[::2]]
    variables = set().union(*(side.free_symbols for side in sides))
    if len(variables) != 1:
        raise Unreadable
    variable = variables.pop()
    # Przedział zapisuje się nierównością liniową, np. x>2 albo |x-1|<3. Trudniejszej uczeń nie
    # rozwiązał, a sympy mogłoby jej szukać rozwiązania bardzo długo.
    inner = [side.args[0] if isinstance(side, Abs) else side for side in sides]
    if not all(side.diff(variable).is_number for side in inner):
        raise Unreadable
    solution = S.Reals
    for left, operator, right in zip(sides, parts[1::2], sides[1:]):
        relation = RELATIONS[operator](left, right)
        if relation in (S.true, S.false):
            raise Unreadable
        solution = solution.intersect(solveset(relation, variable, S.Reals))
    return solution


def read_set_piece(piece: str):
    piece = piece.strip()
    if piece == "R":
        return S.Reals
    if piece == "∅":
        return EmptySet
    if piece.startswith("{") and piece.endswith("}"):
        return FiniteSet(*read_values(piece[1:-1]))
    # Przedział domknięty ⟨2; 5⟩ wpisany z klawiatury jako <2; 5>.
    if piece.startswith("<") and piece.endswith(">"):
        piece = "[" + piece[1:-1] + "]"
    if INEQUALITY.search(piece):
        return read_inequality(piece)
    match = INTERVAL.fullmatch(piece)
    if not match:
        raise Unreadable
    opening, inner, closing = match.groups()
    ends = inner.split(";") if ";" in inner else inner.split(",")
    if len(ends) != 2:
        raise Unreadable
    low, high = read_number(ends[0]), read_number(ends[1])
    if low > high:
        raise ReversedInterval
    # Przy nieskończoności nawias jest zawsze otwarty, nawet gdy ktoś napisze "[".
    return Interval(low, high, opening == "(" or low == -oo, closing == ")" or high == oo)


def set_text(text: str) -> str:
    for old, new in SET_REPLACEMENTS:
        text = text.replace(old, new)
    return text


def read_set(text: str):
    text = set_text(text)
    # "x \in (-3, 1)", "x ∈ (-3, 1)" i dziedzina "D=(0, 11)" to sam przedział.
    text = re.sub(r"^\s*[A-Za-z]\s*(?:\\in(?!fty)|∈|=(?![<>]))\s*", "", text)
    first, *rest = re.split(r"\s*([U∖])\s*", re.sub(r"\s+lub\s+", " U ", text.strip()))
    result = read_set_piece(first)
    for sign, piece in zip(rest[::2], rest[1::2]):
        if sign == "U":
            result = Union(result, read_set_piece(piece))
        # Odjąć można tylko pojedyncze liczby. Inaczej w poleceniu "podaj różnicę A i B"
        # wystarczyłoby przepisać oba przedziały.
        elif piece.startswith("{"):
            result = result - read_set_piece(piece)
        else:
            raise Unreadable
    return result


# Dopisek o parametrze na końcu, np. ", gdzie k \in \mathbb{Z}" albo "k ∈ C" ze starych arkuszy.
PARAMETER = re.compile(
    r"[,;]?\s*(?:gdzie\s*)?[A-Za-z]\s*(?:\\in|∈)\s*(?:\\mathbb\{[ZC]\}|ℤ|[ZC])\s*\.?\s*$"
)


def series_pieces(text: str) -> list[str]:
    text = PARAMETER.sub("", text.replace("$", " "))
    return [NAME_PREFIX.sub("", piece, count=1) for piece in values(text) if piece.strip()]


def read_one_series(text: str) -> tuple[Rational, Rational]:
    # Seria a + k·p jako para (a, p) w jednostkach pi. Na maturze początek i okres to zawsze
    # wymierne wielokrotności pi, więc dalej liczy się dokładnie na ułamkach.
    expr = read_expression(text)
    if len(expr.free_symbols) != 1:
        raise Unreadable
    parameter = expr.free_symbols.pop()
    step = simplify(expr.diff(parameter) / pi)
    start = simplify(expr.subs(parameter, 0) / pi)
    if not (step.is_rational and start.is_rational) or step == 0:
        raise Unreadable
    return start, abs(step)


def read_series(text: str) -> list[tuple[Rational, Rational]]:
    return [read_one_series(piece) for piece in series_pieces(text)]


# π/97 + kπ/97 przy okresie 97π to tysiące reszt; prawdziwa odpowiedź ma ich najwyżej kilkanaście.
MAX_RESIDUES = 1000


def residues(series: list, period: Rational) -> set:
    return {
        (start + j * step) % period for start, step in series for j in range(int(period / step))
    }


def same_series(student: list, expected: list) -> bool:
    # Dwie sumy serii to ten sam zbiór, gdy mają te same reszty z dzielenia przez wspólny okres:
    # kπ to 2kπ razem z π + 2kπ, a -π/6 + kπ to 5π/6 + kπ.
    steps = [step for _, step in student + expected]
    period = Rational(lcm(*(step.p for step in steps)), gcd(*(step.q for step in steps)))
    if sum(period / step for step in steps) > MAX_RESIDUES:
        return False
    return residues(student, period) == residues(expected, period)


def read_equation(text: str) -> Expr:
    sides = text.replace("$", "").split("=")
    if len(sides) != 2:
        raise Unreadable
    difference = read_expression(sides[0]) - read_expression(sides[1])
    if not difference.free_symbols:
        raise Unreadable
    return difference


def decimal_latex(value) -> str:
    # Ułamek dziesiętny jak w arkuszu CKE: 0{,}25. Skończone rozwinięcie ma tylko ułamek,
    # którego mianownik dzieli się wyłącznie przez 2 i 5.
    if not value.is_rational:
        raise Unreadable(f"{value} nie jest ułamkiem dziesiętnym")
    rest = value.q
    for prime in (2, 5):
        while rest % prime == 0:
            rest //= prime
    if rest != 1:
        raise Unreadable(f"{value} nie ma skończonego rozwinięcia dziesiętnego")
    digits = 0
    while (abs(value) * 10**digits).q != 1:
        digits += 1
    whole, fraction = divmod(int(abs(value) * 10**digits), 10**digits)
    sign = "-" if value < 0 else ""
    return sign + str(whole) + (f"{{,}}{str(fraction).zfill(digits)}" if digits else "")


def same_number(first: Expr, second: Expr) -> bool:
    # Granica równa nieskończoności: różnica dwóch nieskończoności to nie zero.
    return first == second or simplify(first - second) == 0


def number_with_unit(text: str) -> tuple[Expr, tuple | None]:
    number, unit = split_unit(TEXT.sub(r" \1 ", text).replace("$", ""))
    return read_number(number), unit


# Ta sama wielkość po przeliczeniu jednostek. Bez jednostki albo z jednostką innego rodzaju,
# np. cm zamiast cm^2, to nie jest ten wynik.
def same_with_unit(student: str, expected: str) -> bool:
    try:
        expected_number, expected_unit = number_with_unit(expected)
        student_number, student_unit = number_with_unit(student)
    except Unreadable:
        return False
    if expected_unit is None or student_unit is None or student_unit[0] != expected_unit[0]:
        return False
    return same_number(student_number * student_unit[1], expected_number * expected_unit[1])


def same_point(first: tuple, second: tuple) -> bool:
    return len(first) == len(second) and all(map(same_number, first, second))


def same_elements(student, expected, equal) -> bool:
    # Zbiory porównuje się przez sprawdzenie każdej pary, bo sqrt(8) i 2*sqrt(2) to ta sama liczba.
    return all(any(equal(a, b) for b in expected) for a in student) and all(
        any(equal(a, b) for a in student) for b in expected
    )


def read(text: str, kind: str):
    if kind not in KINDS:
        raise ValueError(f"nieznany rodzaj wyniku {kind}")
    # "$x=-3 \text{ lub } x=3$": słowo z \text działa jak zwykły tekst między wartościami.
    text = TEXT.sub(r" \1 ", text)
    if kind == "liczba":
        found = blocks(text)
        if len(found) > 1:
            raise Unreadable
        return read_number(found[0])
    if kind == "wartosci":
        return read_values(text)
    if kind == "przedzial":
        return read_set(text)
    if kind == "punkt":
        return read_point(text)
    if kind == "punkty":
        return read_points(text)
    if kind == "serie":
        return read_series(text)
    if kind == "rownanie":
        return read_equation(text)
    return read_expression(FUNCTION_PREFIX.sub("", text.replace("$", ""), count=1))


def same(student, expected, kind: str) -> bool:
    if kind in ("liczba", "wyrazenie"):
        return same_number(student, expected)
    if kind == "wartosci":
        return same_elements(student, expected, same_number)
    if kind == "przedzial":
        return student == expected
    if kind == "punkt":
        return same_point(student, expected)
    if kind == "punkty":
        return same_elements(student, expected, same_point)
    if kind == "serie":
        return same_series(student, expected)
    # Równania są równoważne, gdy jedna różnica stron to stała wielokrotność drugiej.
    ratio = simplify(student / expected)
    return not ratio.free_symbols and ratio != 0 and ratio.is_finite is True


def expected_unit(expected: str) -> tuple | None:
    try:
        return number_with_unit(expected)[1]
    except Unreadable:
        return None


def expected_problem(expected: str, kind: str) -> str | None:
    try:
        read(expected, kind)
    except Unreadable:
        return f"nie da się odczytać wyniku {expected} jako {kind}"
    return None


def in_degrees(text: str) -> bool:
    return "°" in text or "\\circ" in text


def has_pi(text: str) -> bool:
    return "pi" in text or "π" in text


# Kąt wolno podać w radianach, gdy wzorzec jest w stopniach, i odwrotnie. Przelicza się tylko
# zapis z pi bez znaku stopnia, żeby zwykła liczba nie stała się nagle kątem.
def angle_scale(student: str, expected: str) -> Expr:
    if in_degrees(expected) and not in_degrees(student) and has_pi(student):
        return 180 / pi
    if in_degrees(student) and not in_degrees(expected) and has_pi(expected):
        return pi / 180
    return S.One


def equivalent(student: str, expected: str, kind: str) -> bool | None:
    try:
        correct = read(expected, kind)
    except Unreadable as error:
        raise ValueError(f"nie da się odczytać wzorca {expected} jako {kind}") from error
    if len(student) > MAX_LENGTH:
        return None
    try:
        answer = read(student, kind)
    except Unreadable:
        return None
    if kind in ("liczba", "wartosci"):
        scale = angle_scale(student, expected)
        if kind == "liczba":
            answer = answer * scale
        else:
            answer = {value * scale for value in answer}
    return same(answer, correct, kind)


def shown(value: Expr, decimal: bool) -> str:
    if decimal:
        try:
            return decimal_latex(value)
        except Unreadable:
            pass
    return latex(value)


def shown_point(point: tuple, decimal: bool) -> str:
    return "(" + "; ".join(shown(number, decimal) for number in point) + ")"


def nested_fraction(text: str) -> bool:
    for match in re.finditer(r"\\frac", text):
        numerator, end = argument(text, match.end())
        denominator, _ = argument(text, end)
        if "\\frac" in numerator + denominator:
            return True
    return False


def typed_latex(text: str) -> str:
    # Bez wyliczania SymPy spłaszcza ułamek piętrowy i (1/2)/3 drukuje jako 1/2 · 1/3. Odczyt
    # liczy go dobrze, więc podgląd pokazuje wtedy ułamek tak, jak go wpisano.
    if nested_fraction(text):
        text = re.sub(r"\\frac\s*(\d)\s*(\d)", r"\\frac{\1}{\2}", text)
        return re.sub(r"(?<=\d)[.,](?=\d)", "{,}", text)
    # Bez wyliczania: kto wpisał 3^2, widzi 3^2, a nie 9. Wywoływane dopiero po read, więc wpis
    # przeszedł już wszystkie sprawdzenia, a bez wyliczania potęgi nie liczą się wcale.
    shown = latex(
        parse_unevaluated(plain_text(text), TYPED_NAMES, TYPED_TRANSFORMATIONS), order="none"
    )
    # Bez wyliczania 1/3 to 1 razy 1/3 i SymPy drukuje "1 \cdot \frac{1}{3}", a przy potędze albo
    # pierwiastku w mianowniku "1 \frac{1}{2 \sqrt{3}}", co wygląda jak liczba mieszana.
    shown = re.sub(r"(?<![\d.])1 (?:\\cdot )?(?=\\frac\{1\})", "", shown)
    return re.sub(r"(?<=\d)\.(?=\d)", "{,}", with_mixed_numbers(shown, text))


# Odczyt zamienia liczbę mieszaną na ułamek niewłaściwy, a uczeń ma zobaczyć 3 i 4/5 tak, jak
# wpisał. Ułamki wracają po kolei, więc ten sam ułamek wpisany osobno zostaje ułamkiem.
def with_mixed_numbers(shown: str, text: str) -> str:
    for match in MIXED_NUMBER.finditer(text):
        whole, numerator, denominator = (part for part in match.groups() if part)
        shown = shown.replace(
            improper_fraction(match), f"{whole}\\frac{{{numerator}}}{{{denominator}}}", 1
        )
    return shown


# Podgląd pod polem odpowiedzi: uczeń widzi, co aplikacja odczytała, zanim wyśle. None, gdy
# wpisu nie da się odczytać. Kto wpisał 0,25, widzi 0{,}25, a nie \frac{1}{4}.
def read_latex(student: str, kind: str) -> str | None:
    if len(student) > MAX_LENGTH:
        return None
    text = TEXT.sub(r" \1 ", student).replace("$", "")
    decimal = bool(re.search(r"\d[.,]\d|(?<!\d)[.,]\d", student))
    try:
        value = read(student, kind)
        if kind == "rownanie":
            # Strony tak, jak je wpisał uczeń, a nie przeniesione na jedną stronę.
            return " = ".join(typed_latex(side) for side in text.split("="))
        if kind == "liczba":
            number, unit = split_unit(text)
            return typed_latex(number) + (unit[2] if unit else "")
        if kind == "wyrazenie":
            return typed_latex(FUNCTION_PREFIX.sub("", text, count=1))
        if kind == "serie":
            return "; ".join(typed_latex(piece) for piece in series_pieces(text))
    except Unreadable:
        return None
    if kind == "wartosci":
        result = "; ".join(shown(number, decimal) for number in sorted(value, key=default_sort_key))
    elif kind == "punkt":
        result = shown_point(value, decimal)
    elif kind == "punkty":
        result = ", ".join(shown_point(point, decimal) for point in value)
    elif kind in ("liczba", "wyrazenie"):
        result = shown(value, decimal)
    else:
        result = latex(value)
    return with_mixed_numbers(result, text)


EMPTY_PLACE = re.compile(r"\\placeholder\{\}|\{\s*\}")
UNFINISHED = re.compile(r"(?:[-+*/:=<>,;^∖]| U|\\(?:cdot|times|div|pm|in))\s*$")
NEXT_TO_EACH_OTHER = re.compile(r"[\])]\s*[,;]?\s*[\[(]")
LETTER = re.compile(r"(?<![\\A-Za-z])[A-Za-z]")


# Najczęstsze pomyłki w zapisie, od ogólnych do właściwych dla rodzaju wyniku. Przykłady mają
# zmyślone liczby, żeby nie podpowiadały wyniku.
def writing_problem(text: str, kind: str) -> str | None:
    if len(text) > MAX_LENGTH:
        return "Zapis jest za długi. Wpisz sam wynik."
    if EMPTY_PLACE.search(text):
        return "W zapisie zostało puste okienko. Uzupełnij je albo skasuj."
    text = set_text(TEXT.sub(r" \1 ", text)).strip()
    if UNFINISHED.search(text):
        return "Na końcu czegoś brakuje. Dopisz resztę albo skasuj ostatni znak."
    opened, closed = len(re.findall(r"[\[(]", text)), len(re.findall(r"[\])]", text))
    if opened != closed:
        return f"Brakuje nawiasu {'zamykającego' if opened > closed else 'otwierającego'}."
    if kind == "przedzial":
        return interval_problem(text)
    if kind == "punkt":
        return "Punkt ma dwie współrzędne oddzielone średnikiem, np. $(2;\\ 5)$."
    if kind == "punkty":
        return "Każdy punkt wpisz w osobnym nawiasie, np. $(1;\\ 4);\\ (2;\\ 5)$."
    if kind == "rownanie":
        if text.count("=") != 1:
            return "Wpisz jedno równanie z jednym znakiem $=$, np. $y=5x-4$."
        return None if LETTER.search(text) else "W równaniu brakuje niewiadomej, np. $x$."
    if kind == "serie":
        return "Każda seria potrzebuje okresu z literą $k$ i z $\\pi$, np. $a+k\\pi$ albo $a+2k\\pi$."
    if "\\pm" in text or "±" in text:
        return "Zamiast $\\pm$ wpisz liczbę ze znakiem plus albo minus."
    if kind == "wyrazenie":
        return "Wpisz samo wyrażenie, bez znaku $=$." if "=" in text else None
    if kind == "wartosci" and re.fullmatch(r"[\[({].*;.*[\])}]", text):
        return "Wpisz same liczby po średniku, bez nawiasów, np. $2;\\ 5$."
    if kind == "liczba" and ";" in text:
        return "Tu wpisz tylko jedną liczbę."
    if INEQUALITY.search(text):
        return "Wpisz samą liczbę, bez znaku nierówności."
    return "Wpisz same liczby, bez liter i słów." if LETTER.search(text) else None


def interval_problem(text: str) -> str | None:
    if re.search(r"\\neq?(?![a-z])|≠", text):
        return "Zapisz to jako zbiór, np. $\\mathbb{R}\\setminus\\{a\\}$."
    if re.search(r"∖(?!\s*\{)", text):
        return "Po znaku różnicy wpisz liczby w klamrze, np. $\\mathbb{R}\\setminus\\{a\\}$."
    if NEXT_TO_EACH_OTHER.search(text):
        return "Między przedziałami wstaw znak sumy $\\cup$."
    if INEQUALITY.search(text):
        return None
    for piece in re.sub(r"\s*∖\s*\{.*?\}", "", text).split(" U "):
        if piece.strip() == "R":
            continue
        match = INTERVAL.fullmatch(piece.strip())
        if not match:
            return "Przedział wpisz w nawiasach, np. $(2;\\ 5)$ albo $[2;\\ 5)$."
        inner = match[2]
        ends = inner.split(";") if ";" in inner else inner.split(",")
        if len(ends) != 2 or not all(end.strip() for end in ends):
            return "Przedział ma dwa końce oddzielone średnikiem, np. $(1{,}5;\\ 4)$."
        if LETTER.search(inner):
            return "Końce przedziału to liczby, bez liter."
    return None


# Wskazówka pod polem, gdy wpisu nie da się odczytać, a wiadomo dlaczego.
def reading_hint(student: str, kind: str) -> str | None:
    try:
        read(student, kind)
    except ReversedInterval:
        return "Przedział zapisujemy od mniejszej liczby do większej, np. (2; 4)."
    except Unreadable:
        return writing_problem(student, kind)
    return None
