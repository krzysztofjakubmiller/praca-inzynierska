"""arkusz z zegarem

Revision ID: 4a5de68b30ef
Revises: f6c3a9e1d2b8
Create Date: 2026-12-12 01:56:16.785224

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4a5de68b30ef'
down_revision: Union[str, Sequence[str], None] = 'f6c3a9e1d2b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('sheet_attempt',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('account_id', sa.Integer(), nullable=False),
    sa.Column('exam_id', sa.Integer(), nullable=False),
    sa.Column('source_kind_id', sa.Integer(), nullable=False),
    sa.Column('year', sa.SmallInteger(), nullable=False),
    sa.Column('month', sa.SmallInteger(), nullable=False),
    sa.Column('formula', sa.SmallInteger(), nullable=False),
    sa.Column('minutes', sa.SmallInteger(), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('paused_seconds', sa.Integer(), nullable=False),
    sa.CheckConstraint('paused_seconds >= 0', name='sheet_attempt_paused_not_negative'),
    sa.ForeignKeyConstraint(['account_id'], ['account.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['exam_id'], ['exam.id'], ),
    sa.ForeignKeyConstraint(['source_kind_id'], ['source_kind.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('sheet_attempt_by_account', 'sheet_attempt', ['account_id', 'finished_at'], unique=False)
    op.add_column('solution', sa.Column('sheet_attempt_id', sa.Integer(), nullable=True))
    op.add_column('solution', sa.Column('seconds', sa.Integer(), nullable=True))
    op.create_foreign_key(
        'solution_sheet_attempt_id_fkey', 'solution', 'sheet_attempt',
        ['sheet_attempt_id'], ['id'], ondelete='CASCADE',
    )
    op.create_check_constraint('solution_seconds_not_negative', 'solution', 'seconds >= 0')
    op.drop_constraint('solution_mode_valid', 'solution', type_='check')
    op.create_check_constraint(
        'solution_mode_valid', 'solution', "mode in ('cwiczenie', 'losowe', 'powtorka', 'arkusz')"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("delete from solution where mode = 'arkusz'")
    op.drop_constraint('solution_mode_valid', 'solution', type_='check')
    op.create_check_constraint(
        'solution_mode_valid', 'solution', "mode in ('cwiczenie', 'losowe', 'powtorka')"
    )
    op.drop_constraint('solution_seconds_not_negative', 'solution', type_='check')
    op.drop_constraint('solution_sheet_attempt_id_fkey', 'solution', type_='foreignkey')
    op.drop_column('solution', 'seconds')
    op.drop_column('solution', 'sheet_attempt_id')
    op.drop_index('sheet_attempt_by_account', table_name='sheet_attempt')
    op.drop_table('sheet_attempt')
