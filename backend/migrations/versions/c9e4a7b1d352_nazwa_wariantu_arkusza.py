"""nazwa wariantu arkusza

Revision ID: c9e4a7b1d352
Revises: b2d6f0a4c815
Create Date: 2026-12-20 11:30:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c9e4a7b1d352'
down_revision: Union[str, Sequence[str], None] = 'b2d6f0a4c815'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('sheet_variant', sa.Column('name', sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('sheet_variant', 'name')
