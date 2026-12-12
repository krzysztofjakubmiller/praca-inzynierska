"""arkusz sprawdzajacy

Revision ID: 7d2e4b9c1a35
Revises: 50c544f3ed63
Create Date: 2026-12-12 20:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '7d2e4b9c1a35'
down_revision: Union[str, Sequence[str], None] = '50c544f3ed63'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('sheet_attempt', sa.Column('check_sheet', sa.SmallInteger(), nullable=True))


def downgrade() -> None:
    op.drop_column('sheet_attempt', 'check_sheet')
