"""oceny reczne ucznia i admina

Revision ID: a9d4f2c7e613
Revises: e2a7c5f9b184
Create Date: 2026-12-15 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'a9d4f2c7e613'
down_revision: Union[str, Sequence[str], None] = 'e2a7c5f9b184'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Wcześniej {"12": 1} oznaczało punkty ucznia przy każdym zadaniu. Teraz ręczne oceny są tylko
# przy zadaniach otwartych i osobno dla ucznia i admina: {"12": {"uczen": 1}}.
def upgrade() -> None:
    op.execute(
        """
        update sheet_attempt set manual_points = coalesce((
            select jsonb_object_agg(grade.key, jsonb_build_object('uczen', grade.value))
            from jsonb_each(manual_points) as grade
            join task on task.id = grade.key::int
            where task.answer_format = 'otwarte'
        ), '{}')
        where manual_points <> '{}'
        """
    )


def downgrade() -> None:
    op.execute(
        """
        update sheet_attempt set manual_points = coalesce((
            select jsonb_object_agg(grade.key, coalesce(grade.value->'admin', grade.value->'uczen'))
            from jsonb_each(manual_points) as grade
        ), '{}')
        where manual_points <> '{}'
        """
    )
