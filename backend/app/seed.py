from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Exam, SourceKind, Topic

EXAMS = {
    "matura-podstawowa": "Egzamin maturalny z matematyki na poziomie podstawowym",
    "matura-rozszerzona": "Egzamin maturalny z matematyki na poziomie rozszerzonym",
    "e8": "Egzamin ósmoklasisty z matematyki",
}

SOURCE_KINDS = {
    "matura-podstawowa": {
        "maj": "Maj",
        "czerwiec": "Czerwiec",
        "sierpien": "Sierpień",
        "probny": "Próbny",
    },
    "matura-rozszerzona": {"maj": "Maj", "czerwiec": "Czerwiec", "probny": "Próbny"},
    "e8": {"maj": "Maj", "czerwiec": "Czerwiec", "probny": "Próbny"},
}

# Kody takie same jak klucze stacji w frontend/src/maps/*/graph.ts. Kolejność to stały numer
# tematu, nadany według mapy na telefonie, czytanej wierszami od lewego górnego rogu. Nowy temat
# dopisuje się na końcu, żeby numery pozostałych się nie zmieniły.
TOPICS = {
    "matura-podstawowa": {
        "procenty": "Procenty",
        "statystyka": "Statystyka",
        "logarytmy": "Logarytmy",
        "potegi": "Potęgi",
        "kombinatoryka": "Kombinatoryka",
        "rachunek-prawdopodobienstwa": "Rachunek prawdopodobieństwa",
        "algebra": "Algebra",
        "dowody-algebra": "Dowody algebra",
        "rownania-nierownosci": "Równania. Nierówności",
        "wykresy": "Wykresy",
        "wielomiany": "Wielomiany",
        "wartosc-bezwzgledna": "Wartość bezwzględna",
        "funkcja-liniowa": "Funkcja liniowa",
        "uklad-rownan": "Układ równań",
        "geometria-analityczna": "Geometria analityczna",
        "ciagi": "Ciągi",
        "trygonometria": "Trygonometria",
        "funkcja-kwadratowa": "Funkcja kwadratowa",
        "planimetria": "Planimetria",
        "optymalizacja": "Optymalizacja",
        "stereometria": "Stereometria",
        "inne-funkcje": "Inne funkcje",
    },
    "matura-rozszerzona": {
        "trygonometria": "Trygonometria",
        "wartosc-bezwzgledna": "Wartość bezwzględna",
        "wzory-vieta": "Wzory Vieta",
        "funkcja-wykladnicza": "Funkcja wykładnicza",
        "logarytmy": "Logarytmy",
        "kombinatoryka": "Kombinatoryka",
        "dowody-algebra": "Dowody algebra",
        "rachunek-prawdopodobienstwa": "Rachunek prawdopodobieństwa",
        "ciagi": "Ciągi",
        "nieskonczonosc-w-ciagach": "Nieskończoność w ciągach",
        "granice": "Granice",
        "geometria-analityczna": "Geometria analityczna",
        "pochodna": "Pochodna",
        "optymalizacja": "Optymalizacja",
        "planimetria": "Planimetria",
        "stereometria": "Stereometria",
    },
    "e8": {
        "katy-i-symetria": "Kąty i symetria",
        "dlugosci-i-obwody": "Długości i obwody",
        "os-i-uklad-wspolrzednych": "Oś i układ współrzędnych",
        "pierwiastki": "Pierwiastki",
        "pola": "Pola",
        "wyrazenia-i-wzory": "Wyrażenia i wzory",
        "bryly": "Bryły",
        "rownania-i-zadania-tekstowe": "Równania i zadania tekstowe",
        "potegi": "Potęgi",
        "ulamki": "Ułamki",
        "cyfry-podzielnosc": "Cyfry i podzielność",
        "czas-predkosc-skala": "Czas, prędkość, skala",
        "procenty-i-ceny": "Procenty i ceny",
        "liczenie-i-prawdopodobienstwo": "Liczenie i prawdopodobieństwo",
        "proporcje": "Proporcje",
        "dane-i-srednia": "Dane i średnia",
    },
}


# Dopisuje brakujący wiersz albo poprawia pola istniejącego, więc skrypt
# można uruchamiać wiele razy bez dublowania danych.
def save(session: Session, model, key: dict, **values):
    row = session.scalar(select(model).filter_by(**key))
    if row is None:
        row = model(**key)
        session.add(row)
    for field, value in values.items():
        setattr(row, field, value)
    return row


def seed(session: Session) -> None:
    for exam_code, exam_name in EXAMS.items():
        exam = save(session, Exam, {"code": exam_code}, name=exam_name)
        session.flush()  # nowy egzamin dostaje id dopiero po zapisie, a niżej jest potrzebne
        for code, name in SOURCE_KINDS[exam_code].items():
            save(session, SourceKind, {"exam_id": exam.id, "code": code}, name=name)
        for number, (code, name) in enumerate(TOPICS[exam_code].items(), start=1):
            save(session, Topic, {"exam_id": exam.id, "code": code}, name=name, number=number)


if __name__ == "__main__":
    with SessionLocal() as session:
        seed(session)
        session.commit()
    print("Dane startowe zapisane.")
