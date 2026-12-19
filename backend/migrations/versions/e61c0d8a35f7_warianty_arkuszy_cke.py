"""Warianty arkuszy CKE zapisane przez ucznia."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "e61c0d8a35f7"
down_revision = "d83b5f2c9e14"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "sheet_variant",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "account_id",
            sa.Integer(),
            sa.ForeignKey("account.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("exam", sa.Text(), sa.ForeignKey("exam.code"), nullable=False),
        sa.Column("sheet_key", sa.Text(), nullable=False),
        sa.Column("params", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_sheet_variant_account_id", "sheet_variant", ["account_id"])
    op.add_column(
        "sheet_attempt",
        sa.Column(
            "sheet_variant_id",
            sa.Integer(),
            sa.ForeignKey("sheet_variant.id", ondelete="CASCADE"),
            nullable=True,
        ),
    )


def downgrade():
    op.drop_column("sheet_attempt", "sheet_variant_id")
    op.drop_table("sheet_variant")
