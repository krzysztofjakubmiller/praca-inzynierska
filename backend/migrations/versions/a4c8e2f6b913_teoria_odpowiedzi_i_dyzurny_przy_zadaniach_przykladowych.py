"""teoria: odpowiedzi i dyzurny przy zadaniach przykladowych

Revision ID: a4c8e2f6b913
Revises: 8e1f5a3c7b20
Create Date: 2026-12-13 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a4c8e2f6b913'
down_revision: Union[str, Sequence[str], None] = '8e1f5a3c7b20'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'theory_answer',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('account_id', sa.Integer(), nullable=False),
        sa.Column('exercise_key', sa.Text(), nullable=False),
        sa.Column('answer', sa.Text(), nullable=False),
        sa.Column('correct', sa.Boolean(), nullable=False),
        sa.Column(
            'created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False
        ),
        sa.ForeignKeyConstraint(['account_id'], ['account.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'theory_answer_by_account', 'theory_answer', ['account_id', 'exercise_key'], unique=False
    )
    op.add_column('ai_request', sa.Column('exercise_key', sa.Text(), nullable=True))
    op.alter_column('ai_request', 'task_id', existing_type=sa.Integer(), nullable=True)
    op.create_check_constraint(
        'ai_request_task_or_exercise', 'ai_request', '(task_id is null) <> (exercise_key is null)'
    )


def downgrade() -> None:
    op.execute('delete from ai_request where task_id is null')
    op.drop_constraint('ai_request_task_or_exercise', 'ai_request', type_='check')
    op.alter_column('ai_request', 'task_id', existing_type=sa.Integer(), nullable=False)
    op.drop_column('ai_request', 'exercise_key')
    op.drop_index('theory_answer_by_account', table_name='theory_answer')
    op.drop_table('theory_answer')
