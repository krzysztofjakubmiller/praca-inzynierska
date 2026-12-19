import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import FormulaCard

CARD_INSTRUCTIONS = """Karta „Wybrane wzory matematyczne”, którą uczeń ma na maturze (34 strony). Numery to kolejne akapity strony. Na karcie ich nie ma, więc uczniowi mów stronę i miejsce, chyba że sam pyta o akapit. Gdy w podpowiedzi potrzebny jest wzór z karty, powiedz, gdzie leży, i zachęć ucznia, żeby go tam odszukał, zamiast od razu go przepisywać. Gdy nie może go znaleźć albo o niego prosi, podaj go. O tym samym miejscu nie przypominaj w każdej odpowiedzi. Podawaj tylko strony i miejsca wypisane niżej, bo inne numery byłyby zmyślone. Jest tu tylko część karty, więc o wzorze, którego nie widzisz, nie mów, że go w niej nie ma: odeślij do spisu treści na stronie 3. Nie wspominaj o tym spisie."""

# „strona 16”, „na stronie 16”, „str. 16”, „s. 16”, „na 16 stronie”
PAGE_NUMBER = re.compile(r"\b(?:stron\w*|str\.?|s\.)\s*(\d{1,2})\b|\b(\d{1,2})\.?\s+stron", re.IGNORECASE)


# Do modelu idą same nazwy i miejsca wzorów z działu zadania, bo treść wzorów zna sam. Pełną
# treść dostaje tylko dla strony, o którą uczeń pyta, więc długość karty nie podnosi kosztu
# każdego pytania.
def formula_card(session: Session, exam: str, topic: str, questions: list[str]) -> str:
    # Na egzaminie ósmoklasisty tej karty nie ma, a część działów nazywa się tak samo.
    if exam == "e8":
        return ""
    query = select(FormulaCard).order_by(FormulaCard.page, FormulaCard.paragraph)
    rows = session.scalars(query.where(FormulaCard.topics.contains([topic]))).all()
    extra = [row for row in rows if row.extended and exam == "matura-podstawowa"]
    text = ""
    for page in sorted({row.page for row in rows if row not in extra}):
        places = [
            f"{row.paragraph}. {row.name} ({row.place})"
            for row in rows
            if row.page == page and row not in extra
        ]
        text += f"\nStrona {page}: " + "; ".join(places)
    if extra:
        text += "\nZakres rozszerzony, wspominaj tylko, gdy uczeń o to zapyta: " + "; ".join(
            f"{row.name} (strona {row.page}, {row.place})" for row in extra
        )
    asked = [found for question in questions for found in PAGE_NUMBER.findall(question)]
    if asked:
        page = int(asked[-1][0] or asked[-1][1])
        for row in session.scalars(query.where(FormulaCard.page == page)):
            text += (
                f"\nCała treść strony {page}, akapit {row.paragraph}, {row.place}:"
                f" {row.name}: {row.content}"
            )
    return "\n\n" + CARD_INSTRUCTIONS + text if text else ""
