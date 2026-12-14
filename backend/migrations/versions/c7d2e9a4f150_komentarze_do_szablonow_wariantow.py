"""komentarze do szablonow wariantow

Revision ID: c7d2e9a4f150
Revises: a4c8e2f6b913
Create Date: 2026-12-14 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'c7d2e9a4f150'
down_revision: Union[str, Sequence[str], None] = 'a4c8e2f6b913'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'template_comment',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('task_id', sa.Integer(), nullable=False),
        sa.Column('variant', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('done', sa.Boolean(), server_default='false', nullable=False),
        sa.Column(
            'created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False
        ),
        sa.ForeignKeyConstraint(['task_id'], ['task.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_template_comment_task_id'), 'template_comment', ['task_id'], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_template_comment_task_id'), table_name='template_comment')
    op.drop_table('template_comment')
