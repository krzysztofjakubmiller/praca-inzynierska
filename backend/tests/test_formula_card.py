from sqlalchemy import select

from app.formula_card import FORMULA_CARD, formula_card
from app.models import Exam, Topic


def test_page_and_paragraph_point_to_one_place():
    places = [(row["strona"], row["akapit"]) for row in FORMULA_CARD]

    assert len(places) == len(set(places))
    assert places == sorted(places)


def test_topic_gets_only_its_own_paragraphs():
    card = formula_card("matura-podstawowa", "logarytmy")

    assert "Strona 5, ostatnia ramka na dole strony, drugi wiersz: logarytm ilorazu" in card
    assert "symbol Newtona" not in card


def test_card_is_not_mentioned_before_the_e8_exam():
    assert formula_card("matura-podstawowa", "potegi") != ""
    assert formula_card("e8", "potegi") == ""


def test_topics_exist_and_pages_fit_the_card(session):
    topics = set(
        session.scalars(select(Topic.code).join(Exam).where(Exam.code == "matura-podstawowa"))
    )

    assert {topic for row in FORMULA_CARD for topic in row["tematy"]} <= topics
    assert all(4 <= row["strona"] <= 34 for row in FORMULA_CARD)


def test_paragraphs_on_a_page_are_numbered_without_gaps():
    for page in {row["strona"] for row in FORMULA_CARD}:
        numbers = [row["akapit"] for row in FORMULA_CARD if row["strona"] == page]
        assert numbers == list(range(1, len(numbers) + 1))
