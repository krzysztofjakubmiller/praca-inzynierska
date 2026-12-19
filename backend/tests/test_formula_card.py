from app.formula_card import FORMULA_CARD, formula_card


def test_page_and_paragraph_point_to_one_place():
    places = [(row["strona"], row["akapit"]) for row in FORMULA_CARD]

    assert len(places) == len(set(places))
    assert places == sorted(places)


def test_topic_gets_only_its_own_paragraphs():
    card = formula_card("logarytmy")

    assert "Strona 5, ostatnia ramka na dole strony, drugi wiersz: logarytm ilorazu" in card
    assert "symbol Newtona" not in card
    assert formula_card("planimetria") == ""
