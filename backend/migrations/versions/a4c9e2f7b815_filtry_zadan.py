"""filtry zadan

Revision ID: a4c9e2f7b815
Revises: e5b8c2d4f7a1
Create Date: 2026-12-11 18:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'a4c9e2f7b815'
down_revision: Union[str, Sequence[str], None] = 'e5b8c2d4f7a1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'topic_filter',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('topic_id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('number', sa.SmallInteger(), nullable=False),
        sa.ForeignKeyConstraint(['topic_id'], ['topic.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('topic_id', 'code'),
    )
    op.create_table(
        'task_filter',
        sa.Column('task_id', sa.Integer(), nullable=False),
        sa.Column('filter_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['task_id'], ['task.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['filter_id'], ['topic_filter.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('task_id', 'filter_id'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('task_filter')
    op.drop_table('topic_filter')
