"""składy arkuszy

Revision ID: 91be21b677a4
Revises: b5e2c8f1a4d7
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "91be21b677a4"
down_revision = "b5e2c8f1a4d7"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "sheet_composition",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("exam", sa.Text(), sa.ForeignKey("exam.code"), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("selection", JSONB(), nullable=False),
        sa.Column("editions", JSONB(none_as_null=True)),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
    )
    op.add_column("sheet_attempt", sa.Column("composition_key", sa.Text()))
    op.create_index("ix_sheet_attempt_composition_key", "sheet_attempt", ["composition_key"])


def downgrade():
    op.drop_index("ix_sheet_attempt_composition_key", table_name="sheet_attempt")
    op.drop_column("sheet_attempt", "composition_key")
    op.drop_table("sheet_composition")
