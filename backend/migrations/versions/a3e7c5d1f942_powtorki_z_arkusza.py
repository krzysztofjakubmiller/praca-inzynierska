"""karty powtórek dołożone po oddaniu arkusza

Revision ID: a3e7c5d1f942
Revises: c4f8b2e6a913
Create Date: 2026-12-25 22:20:00
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a3e7c5d1f942"
down_revision = "c4f8b2e6a913"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("sheet_attempt", sa.Column("review_cards", postgresql.JSONB(), nullable=True))


def downgrade():
    op.drop_column("sheet_attempt", "review_cards")
