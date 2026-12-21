"""skala w proporcjach

Revision ID: a9d4c7e2b615
Revises: c4e8a2f6d913
Create Date: 2026-12-21 23:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a9d4c7e2b615'
down_revision: Union[str, Sequence[str], None] = 'c4e8a2f6d913'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Skala planu i porównanie mas w różnych jednostkach. W żadnym nie ma czasu ani prędkości.
TASKS = [1303, 1321, 1587, 1612, 1758]


def move(topic: str) -> None:
    op.get_bind().execute(
        sa.text(
            "update task set topic_id = topic.id from topic, exam"
            " where exam.id = topic.exam_id and exam.code = 'e8' and topic.code = :topic"
            " and task.exam_id = exam.id and task.id = any(:tasks)"
        ),
        {"topic": topic, "tasks": TASKS},
    )


def upgrade() -> None:
    move("proporcje")


def downgrade() -> None:
    move("czas-predkosc-skala")
