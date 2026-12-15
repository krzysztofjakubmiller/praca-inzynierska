"""tematy uczone w profilu

Revision ID: b5e1f8c3d047
Revises: c7d2e9a4f150
Create Date: 2026-12-15 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'b5e1f8c3d047'
down_revision: Union[str, Sequence[str], None] = 'c7d2e9a4f150'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'profile',
        sa.Column(
            'studied_topics',
            postgresql.JSONB(astext_type=sa.Text()),
            server_default='{}',
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column('profile', 'studied_topics')
