"""Udostępnienie arkusza maj + grudzień 2026 ósmoklasisty z oryginalnymi zadaniami."""

from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op
from sqlalchemy.orm import Session

revision = "d83b5f2c9e14"
down_revision = "c4e17a90d2b6"
branch_labels = None
depends_on = None

TITLE = "Maj + grudzień 2026 (oryginalne zadania)"


def upgrade():
    db = op.get_bind()
    # W pustej bazie nie ma z czego złożyć arkusza.
    if db.scalar(sa.text("SELECT 1 FROM task LIMIT 1")) is None:
        return

    from app.models import SheetComposition
    from app.sheet_compositions import prepare, saved_selection

    session = Session(bind=db)
    entry = session.scalar(
        sa.select(SheetComposition).where(
            SheetComposition.exam == "e8",
            SheetComposition.approved_at.is_(None),
            SheetComposition.selection.has_key("references"),
        )
    )
    if entry is None:
        return
    selection = saved_selection(session, entry).model_copy(
        update={"title": TITLE, "lesson": False}
    )
    editions, problems = prepare(session, selection)
    if problems:
        raise RuntimeError("; ".join(problems))
    entry.title = TITLE
    entry.selection = selection.model_dump()
    entry.editions = editions
    entry.approved_at = datetime.now(UTC)
    session.flush()


def downgrade():
    op.get_bind().execute(
        sa.text("UPDATE sheet_composition SET approved_at = NULL WHERE title = :title AND exam = 'e8'"),
        {"title": TITLE},
    )
