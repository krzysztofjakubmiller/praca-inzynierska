"""Egzaminy na koncie ucznia zamiast jednego poziomu."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "c3e8a5d17f42"
down_revision = "b7c40e92d5a1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "profile",
        sa.Column("exams", postgresql.ARRAY(sa.Text()), server_default="{}", nullable=False),
    )
    # Uczeń rozszerzenia uczył się dotąd obu poziomów.
    op.execute(
        """
        update profile set exams = case level
            when 'podstawowa' then array['matura-podstawowa']
            when 'rozszerzona' then array['matura-podstawowa', 'matura-rozszerzona']
            else array['e8']
        end
        """
    )
    op.create_check_constraint(
        "profile_exams_valid",
        "profile",
        "exams <@ array['matura-podstawowa', 'matura-rozszerzona', 'e8']"
        " and (not 'e8' = any(exams) or cardinality(exams) = 1)",
    )
    op.drop_constraint("profile_level_valid", "profile")
    op.drop_column("profile", "level")


def downgrade():
    op.add_column("profile", sa.Column("level", sa.Text(), nullable=True))
    op.execute(
        """
        update profile set level = case
            when 'e8' = any(exams) then 'e8'
            when 'matura-rozszerzona' = any(exams) then 'rozszerzona'
            else 'podstawowa'
        end
        """
    )
    op.alter_column("profile", "level", nullable=False)
    op.create_check_constraint(
        "profile_level_valid", "profile", "level in ('podstawowa', 'rozszerzona', 'e8')"
    )
    op.drop_constraint("profile_exams_valid", "profile")
    op.drop_column("profile", "exams")
