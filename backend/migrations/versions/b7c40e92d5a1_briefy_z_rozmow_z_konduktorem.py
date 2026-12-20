"""Briefy dla korepetytora z rozmów ucznia z Konduktorem."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "b7c40e92d5a1"
down_revision = "e5f1a94c7d38"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "brief",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "account_id",
            sa.Integer(),
            sa.ForeignKey("account.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("last_request_id", sa.Integer(), nullable=False),
        sa.Column("talks", sa.SmallInteger(), nullable=False),
        sa.Column("content", postgresql.JSONB(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("cost", sa.Float(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_brief_account_id", "brief", ["account_id"])


def downgrade():
    op.drop_table("brief")
