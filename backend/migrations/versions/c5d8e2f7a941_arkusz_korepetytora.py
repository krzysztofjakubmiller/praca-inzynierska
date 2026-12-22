"""Arkusz ułożony przez korepetytora dla jego uczniów."""

import sqlalchemy as sa
from alembic import op

revision = "c5d8e2f7a941"
down_revision = "f4a9c1e7d263"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("sheet_composition", sa.Column("tutor_id", sa.Integer(), nullable=True))
    op.create_index("ix_sheet_composition_tutor_id", "sheet_composition", ["tutor_id"])


def downgrade():
    # Bez tej kolumny arkusze korepetytorów zobaczyliby wszyscy uczniowie.
    op.execute("delete from sheet_composition where tutor_id is not null")
    op.drop_index("ix_sheet_composition_tutor_id", "sheet_composition")
    op.drop_column("sheet_composition", "tutor_id")
