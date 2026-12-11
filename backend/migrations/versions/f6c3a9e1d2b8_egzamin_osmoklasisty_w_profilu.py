"""egzamin osmoklasisty w profilu

Revision ID: f6c3a9e1d2b8
Revises: a4c9e2f7b815
Create Date: 2026-12-11 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'f6c3a9e1d2b8'
down_revision: Union[str, Sequence[str], None] = 'a4c9e2f7b815'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint('profile_level_valid', 'profile', type_='check')
    op.create_check_constraint(
        'profile_level_valid', 'profile', "level in ('podstawowa', 'rozszerzona', 'e8')"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('profile_level_valid', 'profile', type_='check')
    op.create_check_constraint(
        'profile_level_valid', 'profile', "level in ('podstawowa', 'rozszerzona')"
    )
