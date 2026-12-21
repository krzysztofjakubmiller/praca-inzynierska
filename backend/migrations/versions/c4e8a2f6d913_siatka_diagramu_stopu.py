"""siatka co 10 g w diagramie stopu w zatwierdzonych arkuszach sprawdzających

Zatwierdzony arkusz trzyma kopię zadań, więc poprawka zadania z grudnia 2026 (E8, zad. 1)
nie trafia do niego sama.

Revision ID: c4e8a2f6d913
Revises: b7d3e5f1a042
Create Date: 2026-12-21 15:40:00
"""

import json

import sqlalchemy as sa
from alembic import op

revision = "c4e8a2f6d913"
down_revision = "b7d3e5f1a042"
branch_labels = None
depends_on = None

METALS = ["tytan", "skand", "glin", "magnez", "lit"]


def add_grid(figures: dict | None) -> bool:
    changed = False
    for figure in (figures or {}).values():
        if figure.get("type") == "diagram-slupkowy" and figure.get("categories") == METALS:
            figure["y_minor_step"] = 10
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
                changed |= add_grid(item["task"].get("figures"))
                changed |= add_grid(item["grading"].get("figures"))
        if changed:
            connection.execute(
                sa.text("update sheet_composition set editions = cast(:editions as jsonb) where id = :id"),
                {"editions": json.dumps(editions, ensure_ascii=False), "id": composition_id},
            )


def downgrade():
    pass
