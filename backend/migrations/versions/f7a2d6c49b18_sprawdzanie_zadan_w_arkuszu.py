"""Rozpoczęte podejście do arkusza: data oddania pusta do oddania."""

import sqlalchemy as sa
from alembic import op

revision = "f7a2d6c49b18"
down_revision = "e61c0d8a35f7"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("sheet_attempt", "finished_at", nullable=True, server_default=None)


def downgrade():
    op.execute("DELETE FROM sheet_attempt WHERE finished_at IS NULL")
    op.alter_column("sheet_attempt", "finished_at", nullable=False, server_default=sa.func.now())
