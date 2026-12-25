from fastapi import APIRouter, Depends

from app.accounts import current_account

router = APIRouter(prefix="/api/book", dependencies=[Depends(current_account)])

# Spis tematów z książki „Teraz egzamin ósmoklasisty” (Nowa Era). Korepetytor zaznacza według
# niego, co przerobił z uczniem, a stacje na mapie wychodzą z tych zaznaczeń.
CHAPTERS = {
    "Liczby": {
        "1.1": "Własności liczb",
        "1.2": "Działania na liczbach",
        "1.3": "Ułamki",
        "1.4": "Obliczenia praktyczne",
    },
    "Procenty": {
        "2.1": "Procenty",
        "2.2": "Obliczenia procentowe w praktyce",
    },
    "Potęgi i pierwiastki": {
        "3.1": "Potęgi",
        "3.2": "Pierwiastki",
    },
    "Wyrażenia algebraiczne, równania": {
        "4.1": "Wyrażenia algebraiczne",
        "4.2": "Równania",
        "4.3": "Zadania tekstowe",
    },
    "Planimetria": {
        "5.1": "Własności figur płaskich. Przystawanie figur",
        "5.2": "Twierdzenie Pitagorasa",
        "5.3": "Pola i obwody wielokątów w zadaniach",
        "5.4": "Długość okręgu i pole koła",
        "5.5": "Układ współrzędnych na płaszczyźnie",
    },
    "Geometria przestrzenna": {
        "6.1": "Graniastosłupy",
        "6.2": "Ostrosłupy",
    },
    "Statystyka i rachunek prawdopodobieństwa": {
        "7.1": "Statystyka",
        "7.2": "Rachunek prawdopodobieństwa",
    },
    "Zadania na dowodzenie": {
        "8.1": "Zadania na dowodzenie",
    },
}
NUMBERS = {number for topics in CHAPTERS.values() for number in topics}

# Tematy z książki, po których uczeń umie zrobić co najmniej 75% zadań stacji (szacunek z treści
# zadań). Ułamki mają też działania na liczbach, bo w wielu zadaniach są liczby ujemne, wzory
# równania, bo często wzór trzeba przekształcić, a pola twierdzenie Pitagorasa, bo bez niego nieraz
# nie ma wysokości. Okręgi (5.4) są tylko w pojedynczych zadaniach, więc nie wstrzymują pól
# i obwodów. Dowody (8.1) są w zadaniach z wielu stacji, więc nie mają swojej.
STATIONS = {
    "podzielnosc": ["1.1"],
    "liczenie": ["1.1"],
    "os-liczbowa": ["1.2"],
    "ulamki": ["1.2", "1.3"],
    "czas-predkosc-skala": ["1.4"],
    "proporcje": ["1.4"],
    "procenty-i-ceny": ["2.1", "2.2"],
    "potegi": ["3.1"],
    "pierwiastki": ["3.2"],
    "wyrazenia": ["4.1"],
    "wzory": ["4.1", "4.2"],
    "rownania-i-zadania-tekstowe": ["4.2", "4.3"],
    "katy-i-symetria": ["5.1"],
    "dlugosci-i-obwody": ["5.2", "5.3"],
    "pola": ["5.2", "5.3"],
    "uklad-wspolrzednych": ["5.5"],
    "bryly": ["6.1", "6.2"],
    "diagramy-i-tabele": ["7.1"],
    "srednia": ["7.1"],
    "prawdopodobienstwo": ["7.2"],
}


def done_stations(marked: list[str]) -> list[str]:
    return [code for code, needed in STATIONS.items() if set(needed) <= set(marked)]


@router.get("/e8")
def book():
    return {
        "chapters": [
            {
                "title": title,
                "topics": [{"number": number, "title": name} for number, name in topics.items()],
            }
            for title, topics in CHAPTERS.items()
        ],
        "stations": STATIONS,
    }
