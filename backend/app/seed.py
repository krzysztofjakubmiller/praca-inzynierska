import json
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.filters import FILTERS
from app.models import Exam, FormulaCard, SourceKind, Task, TaskFilter, Topic, TopicFilter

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
        "trojkaty-i-czworokaty": "Trójkąty i czworokąty",
        "stereometria": "Stereometria",
        "okregi": "Okręgi",
    },
    "e8": {
        "katy-i-symetria": "Kąty",
        "dlugosci-i-obwody": "Długości i obwody",
        "os-liczbowa": "Oś liczbowa",
        "pierwiastki": "Pierwiastki",
        "pola": "Pola",
        "wyrazenia": "Wyrażenia",
        "bryly": "Bryły",
        "rownania-i-zadania-tekstowe": "Równania i zadania tekstowe",
        "potegi": "Potęgi",
        "ulamki": "Ułamki",
        "podzielnosc": "Podzielność",
        "czas-predkosc-skala": "Czas i prędkość",
        "procenty-i-ceny": "Procenty",
        "prawdopodobienstwo": "Prawdopodobieństwo",
        "proporcje": "Proporcje",
        "diagramy-i-tabele": "Diagramy i tabele",
        "uklad-wspolrzednych": "Układ współrzędnych",
        "wzory": "Wzory",
        "srednia": "Średnia",
        "liczenie": "Liczenie",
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
    session.flush()
    seed_filters(session)
    seed_formula_card(session)


# Filtry całkowicie wynikają z app/filters.py, więc usunięty stamtąd filtr albo zadanie znika
# też z bazy. Zadania, których w tej bazie jeszcze nie ma, dostaną filtr przy następnym
# uruchomieniu, już po ich publikacji.
def seed_filters(session: Session) -> None:
    kept = []
    for exam_code, topics in FILTERS.items():
        for topic_code, filters in topics.items():
            topic = session.scalar(
                select(Topic).join(Exam).where(Exam.code == exam_code, Topic.code == topic_code)
            )
            for number, (code, (name, task_ids)) in enumerate(filters.items(), start=1):
                row = save(
                    session, TopicFilter, {"topic_id": topic.id, "code": code},
                    name=name, number=number,
                )
                session.flush()
                kept.append(row.id)
                tasks = session.execute(
                    select(Task.id, Task.topic_id).where(Task.id.in_(task_ids))
                ).all()
                wrong = [task_id for task_id, topic_id in tasks if topic_id != topic.id]
                if wrong:
                    raise ValueError(f"zadania {wrong} nie należą do tematu {topic_code}")
                present = {task_id for task_id, _ in tasks}
                session.execute(
                    delete(TaskFilter).where(
                        TaskFilter.filter_id == row.id, TaskFilter.task_id.not_in(present)
                    )
                )
                assigned = set(
                    session.scalars(
                        select(TaskFilter.task_id).where(TaskFilter.filter_id == row.id)
                    )
                )
                session.add_all(
                    TaskFilter(task_id=task_id, filter_id=row.id)
                    for task_id in present - assigned
                )
    session.execute(delete(TopicFilter).where(TopicFilter.id.not_in(kept)))


# Karta CKE, 34 strony: https://bip.cke.gov.pl/attachments/download/9944. Spisana ręcznie, bo
# z PDF-a nie da się odczytać wzorów. Tabela jest przy każdym uruchomieniu wpisywana od nowa.
def seed_formula_card(session: Session) -> None:
    rows = json.loads(Path(__file__).with_name("formula_card.json").read_text(encoding="utf-8"))
    session.execute(delete(FormulaCard))
    session.add_all(
        FormulaCard(
            page=row["strona"],
            paragraph=row["akapit"],
            name=row["nazwa"],
            place=row["miejsce"],
            content=row["tresc"],
            topics=row["tematy"],
            extended=row["rozszerzenie"],
        )
        for row in rows
    )


if __name__ == "__main__":
    with SessionLocal() as session:
        seed(session)
        session.commit()
    print("Dane startowe zapisane.")
