"""Kiedy uczeń zobaczył zadaną pracę domową."""

import sqlalchemy as sa
from alembic import op

revision = "b3e6a9d4c725"
down_revision = "a7d3f5b8c214"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("homework", sa.Column("seen_at", sa.DateTime(timezone=True), nullable=True))


def downgrade():
    op.drop_column("homework", "seen_at")
