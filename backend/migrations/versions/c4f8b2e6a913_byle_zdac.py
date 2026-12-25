"""przełącznik „Byle zdać” w profilu

Revision ID: c4f8b2e6a913
Revises: e9b4c6a2d815
Create Date: 2026-12-26 00:50:00
"""

import sqlalchemy as sa
from alembic import op

revision = "c4f8b2e6a913"
down_revision = "e9b4c6a2d815"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "profile", sa.Column("just_pass", sa.Boolean(), nullable=False, server_default="false")
    )


def downgrade():
    op.drop_column("profile", "just_pass")
