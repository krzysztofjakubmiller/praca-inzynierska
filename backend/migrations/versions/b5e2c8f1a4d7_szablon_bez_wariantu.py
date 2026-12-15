"""szablon bez wariantu

Revision ID: b5e2c8f1a4d7
Revises: f3b8d1e6a297
Create Date: 2026-12-15 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'b5e2c8f1a4d7'
down_revision: Union[str, Sequence[str], None] = 'f3b8d1e6a297'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint('task_template_review_status_valid', 'task_template', type_='check')
    op.create_check_constraint(
        'task_template_review_status_valid',
        'task_template',
        "review_status in ('do-sprawdzenia', 'sprawdzone', 'bez-wariantu')",
    )


def downgrade() -> None:
    op.execute("update task_template set review_status = 'do-sprawdzenia' where review_status = 'bez-wariantu'")
    op.drop_constraint('task_template_review_status_valid', 'task_template', type_='check')
    op.create_check_constraint(
        'task_template_review_status_valid',
        'task_template',
        "review_status in ('do-sprawdzenia', 'sprawdzone')",
    )
