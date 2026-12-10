"""rodzaj odpowiedzi dwa wybory

Revision ID: d7f2a9c4e1b3
Revises: c2a8e5d1f4b6
Create Date: 2026-12-10 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'd7f2a9c4e1b3'
down_revision: Union[str, Sequence[str], None] = 'c2a8e5d1f4b6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint('task_answer_format_valid', 'task', type_='check')
    op.create_check_constraint(
        'task_answer_format_valid',
        'task',
        "answer_format in ('wielokrotny-wybor', 'prawda-falsz', 'dobieranie', 'dwa-wybory', 'otwarte')",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('task_answer_format_valid', 'task', type_='check')
    op.create_check_constraint(
        'task_answer_format_valid',
        'task',
        "answer_format in ('wielokrotny-wybor', 'prawda-falsz', 'dobieranie', 'otwarte')",
    )
