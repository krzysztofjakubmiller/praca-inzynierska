import json
from pathlib import Path

# Karta „Wybrane wzory matematyczne na egzamin maturalny z matematyki” (CKE, 34 strony):
# https://bip.cke.gov.pl/attachments/download/9944
# Spisana ręcznie akapit po akapicie, bo model sam z siebie zmyśla numery stron. Akapity są
# numerowane na każdej stronie od 1, więc strona i akapit razem wskazują jedno miejsce.
# Na karcie tych numerów nie ma, dlatego uczeń dostaje opis miejsca.
FORMULA_CARD = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf-8"))

CARD_INSTRUCTIONS = """Karta „Wybrane wzory matematyczne”, którą uczeń ma na maturze. Gdy w podpowiedzi potrzebny jest wzór z tej listy, powiedz, na której stronie i w którym miejscu strony go znaleźć, i zachęć ucznia, żeby go tam odszukał, zamiast od razu go przepisywać. Gdy uczeń nie może znaleźć wzoru albo o niego prosi, podaj go. O tym samym miejscu nie przypominaj w każdej odpowiedzi. Podawaj tylko strony i miejsca z tej listy. Lista obejmuje tylko fragment karty. Gdy uczeń pyta o wzór spoza niej, nie mów, że karta go nie ma: odeślij do spisu treści na stronie 3. Nie wspominaj o samej liście."""


def formula_card(topic: str) -> str:
    lines = [
        f"- Strona {row['strona']}, {row['miejsce']}: {row['tresc']}"
        for row in FORMULA_CARD
        if topic in row["tematy"]
    ]
    return "\n\n" + CARD_INSTRUCTIONS + "\n" + "\n".join(lines) if lines else ""
