"""komentarz do calego szablonu

Revision ID: f3b8d1e6a297
Revises: a9d4f2c7e613
Create Date: 2026-12-15 10:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'f3b8d1e6a297'
down_revision: Union[str, Sequence[str], None] = 'a9d4f2c7e613'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'template_comment',
        sa.Column('whole_template', sa.Boolean(), server_default='false', nullable=False),
    )


def downgrade() -> None:
    op.drop_column('template_comment', 'whole_template')
