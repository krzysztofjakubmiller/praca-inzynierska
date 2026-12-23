"""Krótszy tytuł arkuszy maj + grudzień 2026, bo wariant nie ma oryginalnych zadań."""

import sqlalchemy as sa
from alembic import op

revision = "f2b6d8a3c471"
down_revision = "e4c7a1d9b852"
branch_labels = None
depends_on = None

LONG = "Maj + grudzień 2026 (oryginalne zadania)"
SHORT = "Maj + grudzień 2026"


def rename(old: str, new: str):
    op.get_bind().execute(
        sa.text("UPDATE sheet_composition SET title = :new WHERE title = :old AND tutor_id IS NULL"),
        {"old": old, "new": new},
    )


def upgrade():
    rename(LONG, SHORT)


def downgrade():
    rename(SHORT, LONG)
