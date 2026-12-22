"""Praca domowa i stały termin zajęć ucznia."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "b7e4d1a95c36"
down_revision = "c8f3b6d0a274"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "homework",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "account_id",
            sa.Integer(),
            sa.ForeignKey("account.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "tutor_id",
            sa.Integer(),
            sa.ForeignKey("account.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("exam", sa.Text(), sa.ForeignKey("exam.code"), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("item_key", sa.Text(), nullable=False),
        sa.Column("task_count", sa.SmallInteger(), nullable=True),
        sa.Column("task_ids", postgresql.JSONB(), server_default="[]", nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "kind in ('notatka', 'temat', 'zadania', 'arkusz')", name="homework_kind_valid"
        ),
    )
    op.create_index("ix_homework_account_id", "homework", ["account_id"])
    op.add_column("account", sa.Column("lesson_weekday", sa.SmallInteger(), nullable=True))
    op.add_column("account", sa.Column("lesson_time", sa.Time(), nullable=True))


def downgrade():
    op.drop_column("account", "lesson_time")
    op.drop_column("account", "lesson_weekday")
    op.drop_table("homework")
