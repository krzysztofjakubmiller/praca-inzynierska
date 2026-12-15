"""reczne punkty w arkuszu

Revision ID: e2a7c5f9b184
Revises: b5e1f8c3d047
Create Date: 2026-12-15 13:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'e2a7c5f9b184'
down_revision: Union[str, Sequence[str], None] = 'b5e1f8c3d047'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'sheet_attempt',
        sa.Column(
            'manual_points',
            postgresql.JSONB(astext_type=sa.Text()),
            server_default='{}',
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column('sheet_attempt', 'manual_points')
