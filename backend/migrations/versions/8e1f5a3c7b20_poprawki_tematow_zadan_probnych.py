"""poprawki tematow zadan probnych

Revision ID: 8e1f5a3c7b20
Revises: 7d2e4b9c1a35
Create Date: 2026-12-12 21:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '8e1f5a3c7b20'
down_revision: Union[str, Sequence[str], None] = '7d2e4b9c1a35'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


TASK = (
    "select task.id from task"
    " join exam on exam.id = task.exam_id"
    " join source_kind on source_kind.id = task.source_kind_id"
    " where exam.code = 'matura-podstawowa' and source_kind.code = 'probny'"
    " and task.year = :year and task.month = :month and task.number = :number"
)
TOPIC = (
    "select topic.id from topic join exam on exam.id = topic.exam_id"
    " where exam.code = 'matura-podstawowa' and topic.code = :topic"
)


def move(year: int, month: int, number: int, topic: str) -> None:
    op.get_bind().execute(
        sa.text(f"update task set topic_id = ({TOPIC}) where id in ({TASK})"),
        {"year": year, "month": month, "number": number, "topic": topic},
    )


def upgrade() -> None:
    # Funkcja logarytmiczna, a nie odczyt z wykresu. Filtr z tematu wykresy zdejmuje seed.
    move(2024, 12, 13, "logarytmy")
    # Dzielenie z resztą, bez potęg.
    move(2026, 3, 1, "algebra")
    # Prawie dosłownie zadanie 30 z sierpnia 2023, z tą samą odpowiedzią.
    op.get_bind().execute(
        sa.text(f"delete from task where id in ({TASK})"),
        {"year": 2022, "month": 12, "number": 5},
    )


def downgrade() -> None:
    move(2024, 12, 13, "wykresy")
    move(2026, 3, 1, "potegi")
    # Usuniętego zadania nie da się odtworzyć bez pliku importu.
