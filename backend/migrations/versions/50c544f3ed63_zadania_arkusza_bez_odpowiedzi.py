"""zadania arkusza bez odpowiedzi

Revision ID: 50c544f3ed63
Revises: 4a5de68b30ef
Create Date: 2026-12-12 02:22:55.369811

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '50c544f3ed63'
down_revision: Union[str, Sequence[str], None] = '4a5de68b30ef'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Puste rozwiązania z arkuszy oddanych przed tą zmianą. Ocenione przez ucznia albo przez AI
# zostają, bo ktoś już z nimi pracował.
EMPTY = """
    solution.mode = 'arkusz' AND solution.points = 0 AND solution.rating IS NULL
    AND NOT EXISTS (SELECT 1 FROM ai_request WHERE ai_request.solution_id = solution.id)
    AND (
        (solution.open_answer IS NULL AND trim(coalesce(solution.answer, '')) = '')
        OR (
            solution.open_answer->>'checked' = 'program'
            AND NOT EXISTS (
                SELECT 1 FROM jsonb_array_elements_text(solution.open_answer->'answers') AS given
                WHERE trim(given) <> ''
            )
        )
        OR (solution.open_answer->>'checked' = 'bez-oceny' AND solution.seconds = 0)
    )
"""


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'sheet_attempt',
        sa.Column(
            'skipped_seconds',
            postgresql.JSONB(astext_type=sa.Text()),
            server_default='{}',
            nullable=False,
        ),
    )
    op.execute(f"""
        UPDATE sheet_attempt SET skipped_seconds = moved.seconds
        FROM (
            SELECT sheet_attempt_id, jsonb_object_agg(task_id::text, seconds) AS seconds
            FROM solution WHERE {EMPTY} GROUP BY sheet_attempt_id
        ) AS moved
        WHERE sheet_attempt.id = moved.sheet_attempt_id
    """)
    op.execute(f"DELETE FROM solution WHERE {EMPTY}")


# Zadania bez odpowiedzi nie wracają jako rozwiązania; w wyniku arkusza po prostu ich zabraknie.
def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('sheet_attempt', 'skipped_seconds')
