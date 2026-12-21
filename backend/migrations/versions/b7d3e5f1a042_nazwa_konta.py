"""Nazwa konta, wpisywana przy rejestracji albo brana z konta Google."""

import sqlalchemy as sa
from alembic import op

revision = "b7d3e5f1a042"
down_revision = "e4a7c2d9f813"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("account", sa.Column("name", sa.Text()))
    op.add_column("registration", sa.Column("name", sa.Text()))


def downgrade():
    op.drop_column("registration", "name")
    op.drop_column("account", "name")
