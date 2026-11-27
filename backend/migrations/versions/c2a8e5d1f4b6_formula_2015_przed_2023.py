"""formula 2015 przed 2023

Revision ID: c2a8e5d1f4b6
Revises: b4e1f7a3c9d2
Create Date: 2026-11-27 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c2a8e5d1f4b6'
down_revision: Union[str, Sequence[str], None] = 'b4e1f7a3c9d2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Matury sprzed 2023 są w formule 2015. Próbne z lat 2021-2022 (informator, arkusze
    # pokazowe) przygotowano już pod formułę 2023, więc zostają przy domyślnej.
    op.execute(
        "update task set formula = 2015 "
        "from source_kind, exam "
        "where source_kind.id = task.source_kind_id and exam.id = task.exam_id "
        "and exam.code <> 'e8' and task.year < 2023 and source_kind.code <> 'probny'"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        "update task set formula = 2023 "
        "from source_kind, exam "
        "where source_kind.id = task.source_kind_id and exam.id = task.exam_id "
        "and exam.code <> 'e8' and task.year < 2023 and source_kind.code <> 'probny'"
    )
