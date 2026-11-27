"""formula zadania

Revision ID: b4e1f7a3c9d2
Revises: a7d2c5e9f1b3
Create Date: 2026-11-27 12:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'b4e1f7a3c9d2'
down_revision: Union[str, Sequence[str], None] = 'a7d2c5e9f1b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'task', sa.Column('formula', sa.SmallInteger(), server_default='2023', nullable=False)
    )
    op.create_check_constraint('task_formula_valid', 'task', 'formula in (2015, 2023)')
    op.drop_constraint('task_source_unique', 'task', type_='unique')
    op.create_unique_constraint(
        'task_source_unique',
        'task',
        ['source_kind_id', 'year', 'month', 'formula', 'number', 'subnumber'],
        postgresql_nulls_not_distinct=True,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('task_source_unique', 'task', type_='unique')
    op.create_unique_constraint(
        'task_source_unique',
        'task',
        ['source_kind_id', 'year', 'month', 'number', 'subnumber'],
        postgresql_nulls_not_distinct=True,
    )
    op.drop_constraint('task_formula_valid', 'task', type_='check')
    op.drop_column('task', 'formula')
