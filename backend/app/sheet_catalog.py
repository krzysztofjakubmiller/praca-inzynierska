from typing import Literal

ExamCode = Literal["matura-podstawowa", "matura-rozszerzona", "e8"]

# Aktualny czas egzaminu, także przy ćwiczeniu ze starszymi arkuszami.
MINUTES = {"matura-podstawowa": 180, "matura-rozszerzona": 180, "e8": 125}
FULL_POINTS = {"matura-podstawowa": 50, "matura-rozszerzona": 50, "e8": 30}
MAY_2025 = "maj-2025-5-2023"
MAY_2026 = "maj-2026-5-2023"
DECEMBER_2026 = "probny-2026-12-2023"
SOURCE_SHEETS = {
    "e8": (MAY_2026, DECEMBER_2026, MAY_2025),
    "matura-podstawowa": (MAY_2026, DECEMBER_2026, MAY_2025),
    "matura-rozszerzona": (MAY_2026, MAY_2025),
}


def sheet_key(source: str, year: int, month: int, formula: int) -> str:
    return f"{source}-{year}-{month}-{formula}"


def sheet_minutes(exam: str, points: int) -> int:
    return round(MINUTES[exam] * points / FULL_POINTS[exam])
