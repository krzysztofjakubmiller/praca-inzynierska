"""Aktualne rysunki w arkuszu maj + grudzień 2026 ósmoklasisty."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.orm import Session

revision = "f2a8c6d41b90"
down_revision = "c9e4a7b1d352"
branch_labels = None
depends_on = None


def upgrade():
    db = op.get_bind()
    # W pustej bazie nie ma z czego złożyć arkusza.
    if db.scalar(sa.text("SELECT 1 FROM task LIMIT 1")) is None:
        return

    from app.models import SheetAttempt, SheetComposition
    from app.sheet_compositions import CompositionIn, edition_key, prepare

    session = Session(bind=db)
    entries = session.scalars(
        sa.select(SheetComposition).where(
            SheetComposition.exam == "e8", SheetComposition.approved_at.is_not(None)
        )
    )
    for entry in entries:
        keys = [edition_key(entry, edition) for edition in entry.editions]
        # Zaczęty arkusz zostaje taki, jaki uczeń zobaczył.
        if session.scalar(
            sa.select(SheetAttempt.id).where(SheetAttempt.composition_key.in_(keys)).limit(1)
        ):
            continue
        editions, problems = prepare(session, CompositionIn.model_validate(entry.selection))
        if problems:
            raise RuntimeError("; ".join(problems))
        entry.editions = editions
    session.flush()


def downgrade():
    pass
