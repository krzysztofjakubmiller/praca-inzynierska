"""Arkusze sprawdzające z maja i grudnia 2026."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "af391cd7e560"
down_revision = "91be21b677a4"
branch_labels = None
depends_on = None

# Kolejność do druku. Litera wskazuje maj lub grudzień, liczba to numer w arkuszu CKE.
SHEETS = {
    "e8": (
        "Ósmoklasista · maj i grudzień 2026",
        15,
        "g1 m2 m3 g3 g4 m5 g8 m8 g11 g9 m12 g13 m13 m14 "
        "m15 g16 m16 m17 g20 g21",
    ),
    "matura-podstawowa": (
        "Matura podstawowa · maj i grudzień 2026",
        25,
        "g1 m2 g2 m4 m5 g5 m9 g7 g8 m13.1 m13.2 g10 g11 m16 g12 m18 g14 m19 "
        "g17 g18.1 g18.2 m28 m29 m31 g24 "
        "m7 m10 m11 g28 g29 m15 g31 m27 m30 g34",
    ),
}


def upgrade():
    db = op.get_bind()
    table = sa.table(
        "sheet_composition",
        sa.column("exam", sa.Text),
        sa.column("title", sa.Text),
        sa.column("selection", JSONB),
    )
    exams = set(db.scalars(sa.text("SELECT code FROM exam")))
    for exam, (title, half, order) in SHEETS.items():
        if exam not in exams:
            continue
        refs = [
            ["maj-2026-5-2023" if key[0] == "m" else "probny-2026-12-2023", key[1:]]
            for key in order.split()
        ]
        selection = {
            "exam": exam,
            "title": title,
            "sources": ["maj-2026-5-2023", "probny-2026-12-2023"],
            "references": refs,
            "points_per_source": half,
            "whole": False,
            "shuffle": False,
            "seed": 19122026,
        }
        exists = sa.select(table.c.title).where(
            table.c.exam == exam, table.c.title == title, table.c.selection == selection
        )
        if db.scalar(exists.limit(1)) is None:
            db.execute(table.insert().values(exam=exam, title=title, selection=selection))


def downgrade():
    # Zapisane składy mogą już mieć rozwiązania uczniów.
    pass
