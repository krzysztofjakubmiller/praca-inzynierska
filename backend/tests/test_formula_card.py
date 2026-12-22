import pytest
from sqlalchemy import select

from app.formula_card import formula_card
from app.models import Exam, FormulaCard, Topic


def card(session, topic, *questions, exam="matura-podstawowa"):
    return formula_card(session, exam, topic, list(questions))


def test_topic_gets_names_and_places_without_content(session):
    text = card(session, "logarytmy", "Pomóż zacząć")

    assert "9. logarytm ilorazu (ostatnia ramka na dole strony, drugi wiersz)" in text
    assert "symbol Newtona" not in text
    assert "Cała treść" not in text


@pytest.mark.parametrize(
    "question",
    ["Co jest na stronie 16 w akapicie 3?", "str. 16?", "a na 16 stronie?", "Strona 16 akapit 3"],
)
def test_page_from_the_question_comes_with_content_in_any_topic(session, question):
    text = card(session, "wykresy", question)

    assert "Cała treść strony 16, akapit 3" in text
    assert r"P = \frac{a^2\sqrt{3}}{4}" in text
    assert "strony 17" not in text


def test_last_mentioned_page_counts(session):
    text = card(session, "logarytmy", "Co jest na stronie 16?", "A na stronie 5?", "Dzięki")

    assert "Cała treść strony 5," in text
    assert "strony 16" not in text


def test_extended_formulas_are_set_apart_only_in_basic_matura(session):
    basic = card(session, "planimetria")
    extended = card(session, "trojkaty-i-czworokaty", exam="matura-rozszerzona")

    assert "twierdzenie sinusów (strona 15, trzecia ramka od góry)" in basic
    assert "Zakres rozszerzony" not in extended
    assert "3. twierdzenie sinusów (trzecia ramka od góry)" in extended


def test_card_is_not_mentioned_before_the_e8_exam(session):
    assert card(session, "potegi") != ""
    assert card(session, "potegi", "strona 5", exam="e8") == ""


def test_topics_exist_and_paragraphs_have_no_gaps(session):
    topics = set(session.scalars(select(Topic.code).join(Exam).where(Exam.code != "e8")))
    rows = session.scalars(
        select(FormulaCard).order_by(FormulaCard.page, FormulaCard.paragraph)
    ).all()

    assert {topic for row in rows for topic in row.topics} <= topics
    assert {row.page for row in rows} == set(range(4, 35))
    for page in range(4, 35):
        numbers = [row.paragraph for row in rows if row.page == page]
        assert numbers == list(range(1, len(numbers) + 1))
