"""Role administratora i korepetytora na koncie."""

import sqlalchemy as sa
from alembic import op

revision = "d5f1c07b3e96"
down_revision = "c3e8a5d17f42"
branch_labels = None
depends_on = None


def upgrade():
    for role in ("is_admin", "is_tutor"):
        op.add_column(
            "account", sa.Column(role, sa.Boolean(), server_default=sa.false(), nullable=False)
        )


def downgrade():
    op.drop_column("account", "is_tutor")
    op.drop_column("account", "is_admin")
