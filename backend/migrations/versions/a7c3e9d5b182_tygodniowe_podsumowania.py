"""Cotygodniowe podsumowania nauki wysyłane mailem i ich ustawienia."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "a7c3e9d5b182"
down_revision = "f2b6d8a3c471"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "weekly_mail",
        sa.Column(
            "account_id",
            sa.Integer(),
            sa.ForeignKey("account.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("enabled", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("weekday", sa.SmallInteger(), server_default="6", nullable=False),
        sa.Column("email", sa.Text()),
        sa.Column("new_email", sa.Text()),
        sa.Column("confirm_hash", sa.Text(), unique=True),
        sa.Column("confirm_expires_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "weekly_report",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "account_id",
            sa.Integer(),
            sa.ForeignKey("account.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("last_day", sa.Date(), nullable=False),
        sa.Column("key_hash", sa.Text(), nullable=False, unique=True),
        sa.Column("numbers", JSONB(), nullable=False),
        sa.Column("description", JSONB(), nullable=False),
        sa.Column("model", sa.Text()),
        sa.Column("cost", sa.Float()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("account_id", "last_day"),
    )


def downgrade():
    op.drop_table("weekly_report")
    op.drop_table("weekly_mail")
