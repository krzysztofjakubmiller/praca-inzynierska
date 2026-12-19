import json
from pathlib import Path

# Karta „Wybrane wzory matematyczne na egzamin maturalny z matematyki” (CKE, 34 strony):
# https://bip.cke.gov.pl/attachments/download/9944
# Spisana ręcznie akapit po akapicie, bo model sam z siebie zmyśla numery stron. Akapity są
# numerowane na każdej stronie od 1, więc strona i akapit razem wskazują jedno miejsce.
# Na karcie tych numerów nie ma, dlatego uczeń dostaje opis miejsca.
FORMULA_CARD = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf-8"))

CARD_INSTRUCTIONS = """Karta „Wybrane wzory matematyczne”, którą uczeń ma na maturze. Gdy w podpowiedzi potrzebny jest wzór z tej listy, powiedz, na której stronie i w którym miejscu strony go znaleźć, i zachęć ucznia, żeby go tam odszukał, zamiast od razu go przepisywać. Gdy uczeń nie może znaleźć wzoru albo o niego prosi, podaj go. O tym samym miejscu nie przypominaj w każdej odpowiedzi. Podawaj tylko strony i miejsca z tej listy. Lista obejmuje wzory do działu tego zadania. Gdy uczeń pyta o coś z tego działu, czego na niej nie ma, powiedz, że w karcie tego nie znajdzie, i wytłumacz to sam. Tylko gdy pyta o wzór z innego działu, odeślij do spisu treści na stronie 3. Nie wspominaj o samej liście."""


def formula_card(exam: str, topic: str) -> str:
    # Na egzaminie ósmoklasisty tej karty nie ma, a część działów nazywa się tak samo.
    if exam == "e8":
        return ""
    lines = [
        f"- Strona {row['strona']}, {row['miejsce']}: {row['tresc']}"
        for row in FORMULA_CARD
        if topic in row["tematy"]
    ]
    return "\n\n" + CARD_INSTRUCTIONS + "\n" + "\n".join(lines) if lines else ""
