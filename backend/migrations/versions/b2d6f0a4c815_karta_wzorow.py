"""karta wzorow

Revision ID: b2d6f0a4c815
Revises: f7a2d6c49b18
Create Date: 2026-12-19 16:30:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'b2d6f0a4c815'
down_revision: Union[str, Sequence[str], None] = 'f7a2d6c49b18'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'formula_card',
        sa.Column('page', sa.SmallInteger(), nullable=False),
        sa.Column('paragraph', sa.SmallInteger(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('place', sa.String(), nullable=False),
        sa.Column('content', sa.String(), nullable=False),
        sa.Column('topics', postgresql.JSONB(), nullable=False),
        sa.Column('extended', sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint('page', 'paragraph'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('formula_card')
