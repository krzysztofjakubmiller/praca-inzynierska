"""poprawione rysunki w zatwierdzonym arkuszu sprawdzającym E8

Zatwierdzony arkusz trzyma kopię zadań, więc nowe rysunki zadań 1510 i 1516 nie trafiają
do niego same.

Revision ID: e2b7f4a91c38
Revises: a9d4c7e2b615
Create Date: 2026-12-22 00:45:00
"""

import json

import sqlalchemy as sa
from alembic import op

revision = "e2b7f4a91c38"
down_revision = "a9d4c7e2b615"
branch_labels = None
depends_on = None

TASKS = [1510, 1516]


def upgrade():
    connection = op.get_bind()
    figures = dict(
        connection.execute(
            sa.text("select id, figures from task where id = any(:ids)"), {"ids": TASKS}
        ).all()
    )
    rows = connection.execute(
        sa.text("select id, editions from sheet_composition where editions is not null")
    ).all()
    for composition_id, editions in rows:
        items = [
            item
            for edition in editions.values()
            for item in edition
            if item["task"]["id"] in figures
        ]
        for item in items:
            item["task"]["figures"] = item["grading"]["figures"] = figures[item["task"]["id"]]
        if items:
            connection.execute(
                sa.text("update sheet_composition set editions = cast(:editions as jsonb) where id = :id"),
                {"editions": json.dumps(editions, ensure_ascii=False), "id": composition_id},
            )


def downgrade():
    pass
