import pytest

from app.equivalence import equivalent, expected_problem, read_latex, reading_hint

SERIES = "$\\frac{\\pi}{6}+2k\\pi$, $\\frac{5\\pi}{6}+2k\\pi$, gdzie $k\\in\\mathbb{Z}$"


@pytest.mark.parametrize(
    "student, expected, kind",
    [
        ("11/24", "$\\frac{11}{24}$", "liczba"),
        ("22/48", "$\\frac{11}{24}$", "liczba"),
        ("11\\div 24", "$\\frac{11}{24}$", "liczba"),
        ("11÷24", "$\\frac{11}{24}$", "liczba"),
        ("1,2", "$p=1{,}2$", "liczba"),
        ("6/5", "$p=1{,}2$", "liczba"),
        ("0.5", "$\\frac{1}{2}$", "liczba"),
        (".5", "$\\frac{1}{2}$", "liczba"),
        ("2,5", "$\\frac{5}{2}$", "liczba"),
        ("p = 1.2", "$p=1{,}2$", "liczba"),
        ("48", "$V=48$", "liczba"),
        ("48 cm", "$48$", "liczba"),
        ("735000", "$735\\,000 \\text{ zł}$", "liczba"),
        ("10 000", "$10\\,000\\text{ m}^2$", "liczba"),
        ("2 pi", "$2\\pi$", "liczba"),
        ("120", "$120^\\circ$", "liczba"),
        ("120", "$120^{\\circ}$", "liczba"),
        ("\\frac{2\\pi}{3}", "$120^{\\circ}$", "liczba"),
        ("2π/3", "$120^\\circ$", "liczba"),
        ("120°", "$\\frac{2\\pi}{3}$", "liczba"),
        ("pi/6; 5pi/6", "$x=30^\\circ$, $x=150^\\circ$", "wartosci"),
        ("2sqrt(13)", "$|BC|=2\\sqrt{13}$", "liczba"),
        ("9/25", "$P(A)=\\frac{9}{25}$", "liczba"),
        ("P(A) = 0,36", "$\\frac{9}{25}$", "liczba"),
        ("f(x) = 3x^2 - 2x", "$3x^2-2x$", "wyrazenie"),
        ("x(3x - 2)", "$f(x)=3x^2-2x$", "wyrazenie"),
        ("2sqrt(2)", "$\\sqrt{8}$", "liczba"),
        ("2√2", "$2\\sqrt{2}$", "liczba"),
        ("\\sqrt[3]{216}", "$6$", "liczba"),
        ("\\sqrt[3]{54}", "$3\\sqrt[3]{2}$", "liczba"),
        ("\\sqrt[3]{-0,125}", "$-0{,}5$", "liczba"),
        ("x√2", "$\\sqrt{2}x$", "wyrazenie"),
        ("xsqrt(2)", "$\\sqrt{2}x$", "wyrazenie"),
        ("\\frac{\\sqrt{3}}{2}", "$\\frac{\\sqrt{3}}{2}$", "liczba"),
        ("sqrt(3)/2", "$\\frac{\\sqrt{3}}{2}$", "liczba"),
        ("2^10", "$1024$", "liczba"),
        ("6:3", "$2$", "liczba"),
        ("-3; 1", "$x=-3$, $x=1$", "wartosci"),
        ("1; -3", "$x=-3$, $x=1$", "wartosci"),
        ("x=1 lub x=-3", "$x=-3$, $x=1$", "wartosci"),
        ("3; -3", "$x=-3 \\text{ lub } x=3$", "wartosci"),
        ("x1 = -3, x2 = 1", "$x_1=-3$, $x_2=1$", "wartosci"),
        ("(-3, 1)", "$x \\in (-3, 1)$", "przedzial"),
        ("(-3; 1)", "$(-3, 1)$", "przedzial"),
        ("D=(0, 11)", "$(0, 11)$", "przedzial"),
        ("(0; 11)", "$D=(0,11)$", "przedzial"),
        ("-3<x<1", "$(-3, 1)$", "przedzial"),
        ("-\\infty", "$-\\infty$", "liczba"),
        ("\\infty", "$+\\infty$", "liczba"),
        ("x > 2", "$(2, +\\infty)$", "przedzial"),
        ("(-oo, 2] U (5, oo)", "$(-\\infty, 2] \\cup (5, +\\infty)$", "przedzial"),
        ("x<=2 lub x>5", "$(-\\infty, 2] \\cup (5, +\\infty)$", "przedzial"),
        ("<2; 5>", "$\\langle 2, 5 \\rangle$", "przedzial"),
        ("[2; 5]", "$\\left\\langle 2, 5 \\right\\rangle$", "przedzial"),
        ("R", "$\\mathbb{R}$", "przedzial"),
        ("\\mathbb{R}\\setminus\\{5\\}", "$(-\\infty, 5) \\cup (5, +\\infty)$", "przedzial"),
        ("x\\in(0;4)\\setminus\\{1;2\\}", "$(0, 1) \\cup (1, 2) \\cup (2, 4)$", "przedzial"),
        ("(0;3)\\cup(5;9)\\setminus\\{2\\}", "$(0, 2) \\cup (2, 3) \\cup (5, 9)$", "przedzial"),
        ("(-\\infty;5)\\cup(5;\\infty)", "$\\mathbb{R}\\setminus\\{5\\}$", "przedzial"),
        ("∅", "$\\emptyset$", "przedzial"),
        ("(2; -1)", "$(2, -1)$", "punkt"),
        ("(2,-1)", "$P=(2, -1)$", "punkt"),
        ("x=2, y=-1", "$x=2$, $y=-1$", "punkt"),
        ("\\left(\\frac{16}{5};-2\\right)", "$(\\frac{16}{5}, -2)$", "punkt"),
        ("A=\\left(2;-1\\right)", "$(2, -1)$", "punkt"),
        ("(-4;-5); (4;3)", "$(4, 3)$, $(-4, -5)$", "punkty"),
        ("(4,3), (-4,-5)", "$(4, 3)$, $(-4, -5)$", "punkty"),
        ("C_1=(4; 3) lub C_2=(-4; -5)", "$(4, 3)$, $(-4, -5)$", "punkty"),
        ("\\left(\\sqrt{8};1\\right),(0;0)", "$(0, 0)$, $(2\\sqrt{2}, 1)$", "punkty"),
        ("(sqrt(8); 1)", "$(2\\sqrt{2}, 1)$", "punkty"),
        ("x=\\frac{\\pi}{6}+2k\\pi; x=\\frac{5\\pi}{6}+2k\\pi", SERIES, "serie"),
        ("5pi/6 + 2 pi n, pi/6 + 2 pi n, n \\in \\mathbb{Z}", SERIES, "serie"),
        ("x=\\frac{13\\pi}{6}+2k\\pi lub x=-\\frac{7\\pi}{6}-2k\\pi", SERIES, "serie"),
        ("k\\pi", "$\\pi + 2k\\pi$, $2k\\pi$, gdzie $k \\in \\mathbb{Z}$", "serie"),
        ("-\\frac{\\pi}{6}+k\\pi", "$x=\\frac{5\\pi}{6}+k\\pi$, gdzie $k\\in C$", "serie"),
        (
            "\\frac{\\pi k}{2}; \\frac{\\pi}{12}+\\frac{\\pi k}{2}; -\\frac{\\pi}{12}+\\frac{\\pi k}{2}",
            "$\\frac{\\pi k}{2}$, $-\\frac{\\pi}{12}+\\frac{\\pi k}{2}$ oraz "
            "$\\frac{\\pi}{12}+\\frac{\\pi k}{2}$, gdzie $k\\in\\mathbb{Z}$",
            "serie",
        ),
        ("\\frac{k\\pi}{5}", "$\\frac{2k\\pi}{5}$, $\\frac{\\pi}{5}+\\frac{2k\\pi}{5}$", "serie"),
        ("y = 2x + 1", "$y=2x+1$", "rownanie"),
        ("2x - y + 1 = 0", "$y=2x+1$", "rownanie"),
        ("4x - 2y = -2", "$y=2x+1$", "rownanie"),
        ("x(3x - 2)", "$3x^2-2x$", "wyrazenie"),
        ("57km/h", "$57\\,\\frac{\\text{km}}{\\text{h}}$", "liczba"),
        ("57 km/h", "$57$", "liczba"),
        ("57\\frac{km}{h}", "$57$", "liczba"),
        ("12cm^2", "$12\\text{ cm}^2$", "liczba"),
        ("12 cm²", "$12\\text{ cm}^2$", "liczba"),
        ("750ml", "$750$", "liczba"),
        ("5zł", "$5\\text{ zł}$", "liczba"),
        ("2,5h", "$2{,}5$", "liczba"),
        ("x=100mm, y=60mm", "$x=100\\text{ mm}$, $y=60\\text{ mm}$", "wartosci"),
        ("400 klientów", "$400$", "liczba"),
        ("25\\%", "$25\\%$", "liczba"),
        ("25 %", "$25\\%$", "liczba"),
        ("25", "$25\\%$", "liczba"),
        ("12,5%; 50%", "$12{,}5\\%$, $50\\%$", "wartosci"),
        ("|-3|", "$3$", "liczba"),
        ("\\left|-3\\right|", "$3$", "liczba"),
        ("\\frac{1}{2}|m^2-m-2|", "$P(m)=\\frac{1}{2}|m^{2}-m-2|$", "wyrazenie"),
        ("|(m-2)(m+1)|/2", "$P(m)=\\frac{1}{2}|m^{2}-m-2|$", "wyrazenie"),
        ("\\vert 2-x\\vert", "$|x-2|$", "wyrazenie"),
        ("2|x|+|x-1|", "$|2x|+|1-x|$", "wyrazenie"),
        ("||x|-1|", "$|1-|x||$", "wyrazenie"),
        ("|x-1|<3", "$(-2, 4)$", "przedzial"),
    ],
)
def test_equivalent_answers(student, expected, kind):
    assert equivalent(student, expected, kind) is True


@pytest.mark.parametrize(
    "student, expected, kind",
    [
        ("11/25", "$\\frac{11}{24}$", "liczba"),
        ("0,46", "$\\frac{11}{24}$", "liczba"),
        ("-2sqrt(2)", "$2\\sqrt{2}$", "liczba"),
        ("2", "$2\\pi$", "liczba"),
        ("pi/3", "$120^\\circ$", "liczba"),
        ("2pi/3", "$120$", "liczba"),
        ("-3", "$x=-3$, $x=1$", "wartosci"),
        ("-3; 1; 2", "$x=-3$, $x=1$", "wartosci"),
        ("[-3, 1]", "$(-3, 1)$", "przedzial"),
        ("\\infty", "$-\\infty$", "liczba"),
        ("1000", "$+\\infty$", "liczba"),
        ("x < 2", "$(2, +\\infty)$", "przedzial"),
        ("\\mathbb{R}\\setminus\\{4\\}", "$(-\\infty, 5) \\cup (5, +\\infty)$", "przedzial"),
        ("(-1; 2)", "$(2, -1)$", "punkt"),
        ("(4; 3)", "$(4, 3)$, $(-4, -5)$", "punkty"),
        ("(3; 4); (-4; -5)", "$(4, 3)$, $(-4, -5)$", "punkty"),
        ("(4; 3); (-4; -5); (1; 0)", "$(4, 3)$, $(-4, -5)$", "punkty"),
        ("\\frac{\\pi}{6}+2k\\pi", SERIES, "serie"),
        ("\\frac{\\pi}{6}+k\\pi; \\frac{5\\pi}{6}+k\\pi", SERIES, "serie"),
        ("\\frac{\\pi}{6}+2k\\pi; \\frac{5\\pi}{6}+2k\\pi; \\pi+2k\\pi", SERIES, "serie"),
        ("\\frac{\\pi}{3}+2k\\pi; \\frac{5\\pi}{6}+2k\\pi", SERIES, "serie"),
        ("y = 2x - 1", "$y=2x+1$", "rownanie"),
        ("3x^2 + 2x", "$3x^2-2x$", "wyrazenie"),
        ("0,25", "$25\\%$", "liczba"),
        ("58 km/h", "$57$", "liczba"),
        ("x-2", "$|x-2|$", "wyrazenie"),
        ("|x|-1", "$|x-1|$", "wyrazenie"),
    ],
)
def test_different_answers(student, expected, kind):
    assert equivalent(student, expected, kind) is False


@pytest.mark.parametrize(
    "student, expected, kind",
    [
        ("", "$2$", "liczba"),
        ("nie wiem", "$2$", "liczba"),
        ("2 + * 3", "$6$", "liczba"),
        ("(2", "$2$", "liczba"),
        ("1/0", "$2$", "liczba"),
        ("__import__('os')", "$2$", "liczba"),
        ("pi.n(20000)", "$2$", "liczba"),
        ("x.n(5)", "$2$", "liczba"),
        ("sqrt.x", "$2$", "liczba"),
        ("(2).n(5)", "$2$", "liczba"),
        ("2.n(5)", "$2$", "liczba"),
        ("9^9^9^9", "$2$", "liczba"),
        ("(((9^{99})^{99})^{99})^{9}", "$5$", "liczba"),
        (r"(\sqrt{2}+\sqrt{3}+\sqrt{5}+\sqrt{7})^{99}", "$5$", "liczba"),
        ("(((x+9)^{99})^{99})^{99}", "$x^2$", "wyrazenie"),
        ("(x+y+z+a+b)^{10}", "$x^2$", "wyrazenie"),
        ("x^{97}+x+1>0", "$(1, 2)$", "przedzial"),
        (r"\sqrt{x+1}+\sqrt{x+2}+\sqrt{x+3}>x", "$(1, 2)$", "przedzial"),
        ("|x-1|+|x-2|+|x-3|>x", "$(1, 2)$", "przedzial"),
        ("1" * 300, "$2$", "liczba"),
        ("(1, 2, 3)", "$(1, 2)$", "przedzial"),
        ("2x + 1", "$y=2x+1$", "rownanie"),
        ("|x-1", "$|x-1|$", "wyrazenie"),
        ("2a", "$2$", "liczba"),
        ("57km/godz", "$57$", "liczba"),
        ("2(4; 3); (-4; -5)", "$(4, 3)$, $(-4, -5)$", "punkty"),
        ("(4; 3)); (-4; -5)", "$(4, 3)$, $(-4, -5)$", "punkty"),
        ("(4); (-4; -5)", "$(4, 3)$, $(-4, -5)$", "punkty"),
        ("\\frac{\\pi}{6}", SERIES, "serie"),
        ("\\frac{\\pi}{6}+k^2\\pi", SERIES, "serie"),
        ("\\frac{\\pi}{6}+k\\pi n", SERIES, "serie"),
        ("1+2k\\pi", SERIES, "serie"),
    ],
)
def test_unreadable_answer_is_not_wrong(student, expected, kind):
    assert equivalent(student, expected, kind) is None


def test_unreadable_expected_is_a_data_error():
    with pytest.raises(ValueError):
        equivalent("2", "$\\log_2 4$", "liczba")


def test_expected_problem_names_the_result():
    assert expected_problem("$x=-3$, $x=1$", "wartosci") is None
    assert expected_problem("$x \\neq 2$", "przedzial") == (
        "nie da się odczytać wyniku $x \\neq 2$ jako przedzial"
    )


@pytest.mark.parametrize(
    "student, kind, shown",
    [
        ("11/24", "liczba", "\\frac{11}{24}"),
        ("0,25", "liczba", "0{,}25"),
        ("1/3", "liczba", "\\frac{1}{3}"),
        ("2sqrt(3)", "liczba", "2 \\sqrt{3}"),
        ("2\\sqrt[3]{5}", "liczba", "2 \\sqrt[3]{5}"),
        ("\\sqrt[3]{-8}", "liczba", "\\sqrt[3]{-8}"),
        ("48 cm", "liczba", "48\\ \\text{cm}"),
        ("x=1 lub x=-3", "wartosci", "-3; 1"),
        ("(2; -1,5)", "punkt", "(2; -1{,}5)"),
        ("(-3; 1]", "przedzial", "\\left(-3, 1\\right]"),
        ("y=2x+1", "rownanie", "y = 2 x + 1"),
        ("x(3x-2)", "wyrazenie", "x \\left(3 x - 2\\right)"),
        ("3^2", "liczba", "3^{2}"),
        ("22/48", "liczba", "\\frac{22}{48}"),
        ("1/2+1/3", "liczba", "\\frac{1}{2} + \\frac{1}{3}"),
        (r"\frac{1}{2\sqrt{3}}", "liczba", r"\frac{1}{2 \sqrt{3}}"),
        (r"2+\frac{1}{4^{3}}", "liczba", r"2 + \frac{1}{4^{3}}"),
        ("21*(1/3)", "liczba", "21 \\cdot \\frac{1}{3}"),
        ("2(3+1)", "liczba", "2 \\left(3 + 1\\right)"),
        ("x√2", "wyrazenie", "x \\sqrt{2}"),
        ("2\\div 5", "liczba", "\\frac{2}{5}"),
        ("2\\cdot5\\cdot5{,}1", "liczba", "2 \\cdot 5 \\cdot 5{,}1"),
        ("1,5x+0,5", "wyrazenie", "1{,}5 x + 0{,}5"),
        ("9^9^9^9", "liczba", None),
        ("\\sqrt[3]{9^{9^{9}}}", "liczba", None),
        ("\\sqrt[9^{9^{9}}]{2}", "liczba", None),
        ("25\\%", "liczba", "25"),
        ("12cm^2", "liczba", "12\\ \\text{cm}^{2}"),
        ("57\\frac{km}{h}", "liczba", "57\\ \\text{km/h}"),
        ("400 klientów", "liczba", "400"),
        ("(4;3); (-4;-5,5)", "punkty", "(4; 3), (-4; -5{,}5)"),
        ("x=\\frac{\\pi}{6}+2k\\pi; x=-k\\pi", "serie", "\\frac{\\pi}{6} + 2 k \\pi; - k \\pi"),
        ("2|x-1|", "wyrazenie", "2 \\left|{x - 1}\\right|"),
        ("|-3|", "liczba", "\\left|{-3}\\right|"),
        ("\\frac12|m^2-m-2|", "wyrazenie", "\\frac{1}{2} \\left|{m^{2} - m - 2}\\right|"),
        ("\\frac{26}{6}", "liczba", "\\frac{26}{6}"),
        ("\\lim_{n\\to\\infty}\\frac{2n+1}{n}=2", "liczba", "2"),
        ("4\\frac{2}{6}", "liczba", "4\\frac{2}{6}"),
        ("x=3\\frac{4}{5}", "rownanie", "x = 3\\frac{4}{5}"),
        ("5\\frac{3}{4}+\\frac{23}{4}", "wyrazenie", "5\\frac{3}{4} + \\frac{23}{4}"),
        ("\\frac{\\frac12}{3}", "liczba", "\\frac{\\frac{1}{2}}{3}"),
        ("\\frac{1+\\frac{1}{2}}{0,75}", "liczba", "\\frac{1+\\frac{1}{2}}{0{,}75}"),
    ],
)
def test_preview_shows_what_was_read(student, kind, shown):
    assert read_latex(student, kind) == shown


@pytest.mark.parametrize(
    "student, expected",
    [("\\frac{\\frac12}{3}", "\\frac{1}{6}"), ("\\frac{1}{\\frac{2}{3}}", "1{,}5")],
)
def test_nested_fraction_is_read_as_one_fraction(student, expected):
    assert equivalent(student, expected, "liczba")


@pytest.mark.parametrize("student", ["", "nie wiem", "pi.n(20)", "1" * 300])
def test_preview_of_unreadable_answer_is_none(student):
    assert read_latex(student, "liczba") is None


@pytest.mark.parametrize(
    ("student", "expected", "kind"),
    [
        (r"1\frac{4}{5}", r"\frac{9}{5}", "liczba"),
        (r"-2\frac12", "-2,5", "liczba"),
        (r"3\cdot1\frac{1}{3}", "4", "liczba"),
        (r"1\frac12\pi", r"\frac{3\pi}{2}", "liczba"),
        (r"(1\frac{4}{5},3)", r"(\frac{9}{5}, 3)", "przedzial"),
        (r"(1\frac{4}{5};3)", r"(\frac{9}{5}, 3)", "przedzial"),
        (r"(1\frac12;2\frac13)", r"(\frac{3}{2}, \frac{7}{3})", "punkt"),
    ],
)
def test_mixed_number(student, expected, kind):
    assert equivalent(student, expected, kind) is True


def test_mixed_number_is_not_a_product():
    assert equivalent(r"1\frac{4}{5}", r"\frac{4}{5}", "liczba") is False
    assert equivalent(r"2\cdot\frac{1}{3}", r"\frac{2}{3}", "liczba") is True
    assert equivalent(r"x^2\frac{1}{3}", r"\frac{x^2}{3}", "wyrazenie") is True


def test_mixed_number_preview_keeps_the_mixed_number():
    assert read_latex(r"(1\frac{4}{5},3)", "przedzial") == r"\left(1\frac{4}{5}, 3\right)"
    assert read_latex(r"(2;5\frac{2}{3})", "punkt") == r"(2; 5\frac{2}{3})"
    assert read_latex(r"2; 1\frac{1}{2}", "wartosci") == r"1\frac{1}{2}; 2"


def test_reversed_interval_gets_a_hint():
    assert read_latex("(4;2)", "przedzial") is None
    assert "od mniejszej liczby do większej" in reading_hint("(4;2)", "przedzial")
    assert reading_hint("(2;4)", "przedzial") is None


@pytest.mark.parametrize(
    "student, kind, reason",
    [
        ("(-\\infty,-\\frac{4}{3}\\rangle\\langle2,+\\infty)", "przedzial", "znak sumy"),
        ("(-\\infty;1),(3;\\infty)", "przedzial", "znak sumy"),
        ("(1;2)\\cup", "przedzial", "Na końcu czegoś brakuje"),
        ("1;2", "przedzial", "w nawiasach"),
        ("(1;2", "przedzial", "nawiasu zamykającego"),
        ("1;2)", "przedzial", "nawiasu otwierającego"),
        ("(1,5,3)", "przedzial", "oddzielone średnikiem"),
        ("(a;b)", "przedzial", "bez liter"),
        ("x\\ne2", "przedzial", "jako zbiór"),
        ("[0;5]\\setminus[3;8]", "przedzial", "Po znaku różnicy"),
        ("\\mathbb{R}\\setminus", "przedzial", "Na końcu czegoś brakuje"),
        ("\\frac{\\placeholder{}}{2}", "liczba", "puste okienko"),
        ("\\sqrt{}", "liczba", "puste okienko"),
        ("3\\cdot", "liczba", "Na końcu czegoś brakuje"),
        ("2;3", "liczba", "jedną liczbę"),
        (">2", "liczba", "nierówności"),
        ("2x", "liczba", "bez liter"),
        ("2\\pm1", "liczba", "Zamiast"),
        ("(1;2)", "wartosci", "bez nawiasów"),
        ("(2 3)", "punkt", "dwie współrzędne"),
        ("1;2;3;4", "punkty", "osobnym nawiasie"),
        ("2x+1", "rownanie", "jednym znakiem"),
        ("2=2", "rownanie", "niewiadomej"),
        ("x+1=0", "wyrazenie", "bez znaku"),
        ("\\frac{\\pi}{6}", "serie", "okresu"),
        ("1" * 201, "liczba", "za długi"),
    ],
)
def test_unreadable_answer_tells_what_is_wrong(student, kind, reason):
    assert reason in reading_hint(student, kind)


def test_no_hint_when_the_reason_is_unknown():
    assert reading_hint("2=2", "liczba") is None
