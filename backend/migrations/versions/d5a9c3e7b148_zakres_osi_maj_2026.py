"""zakres osi x w zadaniach 13.1 i 13.2 z maja 2026 w zatwierdzonych arkuszach sprawdzających

Zatwierdzony arkusz trzyma kopię zadań, więc poprawka zadań z maja 2026 (matura podstawowa,
zad. 13.1 i 13.2) nie trafia do niego sama.

Revision ID: d5a9c3e7b148
Revises: b8d4f1a6c293
Create Date: 2026-12-25 17:00:00
"""

import json

import sqlalchemy as sa
from alembic import op

revision = "d5a9c3e7b148"
down_revision = "b8d4f1a6c293"
branch_labels = None
depends_on = None

LINE = [{"kind": "liniowa", "through": [[-2, 0], [0, -3]]}]


def set_range(figures: dict | None) -> bool:
    changed = False
    for figure in (figures or {}).values():
        if (
            figure.get("type") == "uklad-wspolrzednych"
            and figure.get("graphs") == LINE
            and figure.get("x") == [-6, 3]
        ):
            figure["x"] = [-5, 5]
            changed = True
    return changed


def upgrade():
    connection = op.get_bind()
    rows = connection.execute(
        sa.text("select id, editions from sheet_composition where editions is not null")
    ).all()
    for composition_id, editions in rows:
        changed = False
        for items in editions.values():
            for item in items:
                changed |= set_range(item["task"].get("figures"))
                changed |= set_range(item["grading"].get("figures"))
        if changed:
            connection.execute(
                sa.text("update sheet_composition set editions = cast(:editions as jsonb) where id = :id"),
                {"editions": json.dumps(editions, ensure_ascii=False), "id": composition_id},
            )


def downgrade():
    pass
