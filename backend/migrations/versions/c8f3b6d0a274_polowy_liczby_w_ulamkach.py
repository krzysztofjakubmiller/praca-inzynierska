"""polowy liczby w ulamkach

Revision ID: c8f3b6d0a274
Revises: e2b7f4a91c38
Create Date: 2026-12-22 01:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'c8f3b6d0a274'
down_revision: Union[str, Sequence[str], None] = 'e2b7f4a91c38'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def move(topic: str) -> None:
    # Każda następna liczba to połowa poprzedniej, więc zadanie sprawdza dzielenie ułamków.
    op.get_bind().execute(
        sa.text(
            "update task set topic_id = topic.id from topic, exam"
            " where exam.id = topic.exam_id and exam.code = 'e8' and topic.code = :topic"
            " and task.exam_id = exam.id and task.id = 1342"
        ),
        {"topic": topic},
    )


def upgrade() -> None:
    move("ulamki")


def downgrade() -> None:
    move("liczenie-i-prawdopodobienstwo")
