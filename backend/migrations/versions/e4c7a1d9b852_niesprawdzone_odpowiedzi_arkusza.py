"""Odpowiedzi zaznaczone w nieoddanym arkuszu, których uczeń nie sprawdził przyciskiem."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "e4c7a1d9b852"
down_revision = "d9f1b7c4e263"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("sheet_attempt", sa.Column("draft", JSONB))


def downgrade():
    op.drop_column("sheet_attempt", "draft")
