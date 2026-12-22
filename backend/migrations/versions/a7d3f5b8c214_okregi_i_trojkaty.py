"""okręgi i trójkąty na rozszerzeniu

Revision ID: a7d3f5b8c214
Revises: c5d8e2f7a941
Create Date: 2026-12-22 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a7d3f5b8c214'
down_revision: Union[str, Sequence[str], None] = 'c5d8e2f7a941'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Zadania z okręgiem. Reszta dawnej planimetrii zostaje w temacie pod nową nazwą.
CIRCLES = [
    893, 923, 924, 950, 951, 979, 1009, 1038, 1052, 1067, 1082, 1096, 1127, 1128, 1168, 1171,
    1196, 1197, 1212, 1225,
]


def rename(old: str, code: str, name: str) -> None:
    op.get_bind().execute(
        sa.text(
            "update topic set code = :code, name = :name from exam"
            " where exam.id = topic.exam_id and exam.code = 'matura-rozszerzona'"
            " and topic.code = :old"
        ),
        {"old": old, "code": code, "name": name},
    )


def move(topic: str) -> None:
    op.get_bind().execute(
        sa.text(
            "update task set topic_id = topic.id from topic, exam"
            " where exam.id = topic.exam_id and exam.code = 'matura-rozszerzona'"
            " and topic.code = :topic and task.exam_id = exam.id and task.id = any(:tasks)"
        ),
        {"topic": topic, "tasks": CIRCLES},
    )


# Tematy zaznaczone jako przerobione na zajęciach, zapisane w profilu kodami.
def update_studied(old: list[str], new: list[str]) -> None:
    connection = op.get_bind()
    rows = connection.execute(
        sa.text("select account_id, studied_topics -> 'matura-rozszerzona' from profile")
    ).all()
    for account_id, codes in rows:
        if codes and set(old) & set(codes):
            codes = sorted((set(codes) - set(old)) | set(new))
            connection.execute(
                sa.text(
                    "update profile set studied_topics = jsonb_set(studied_topics,"
                    " '{matura-rozszerzona}', to_jsonb(cast(:codes as text[])))"
                    " where account_id = :id"
                ),
                {"codes": codes, "id": account_id},
            )


def upgrade() -> None:
    rename("planimetria", "trojkaty-i-czworokaty", "Trójkąty i czworokąty")
    op.execute(
        "insert into topic (exam_id, code, name, number)"
        " select id, 'okregi', 'Okręgi', 17 from exam where code = 'matura-rozszerzona'"
    )
    move("okregi")
    update_studied(["planimetria"], ["okregi", "trojkaty-i-czworokaty"])


def downgrade() -> None:
    move("trojkaty-i-czworokaty")
    op.execute(
        "delete from topic using exam where exam.id = topic.exam_id"
        " and exam.code = 'matura-rozszerzona' and topic.code = 'okregi'"
    )
    rename("trojkaty-i-czworokaty", "planimetria", "Planimetria")
    update_studied(["okregi", "trojkaty-i-czworokaty"], ["planimetria"])
