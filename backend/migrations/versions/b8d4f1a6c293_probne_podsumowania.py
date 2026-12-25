"""Próbne podsumowania tygodnia, które nie zajmują miejsca prawdziwych."""

import sqlalchemy as sa
from alembic import op

revision = "b8d4f1a6c293"
down_revision = "a7c3e9d5b182"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "weekly_report", sa.Column("trial", sa.Boolean(), server_default=sa.false(), nullable=False)
    )
    op.drop_constraint("weekly_report_account_id_last_day_key", "weekly_report")
    op.create_index(
        "weekly_report_one_per_week",
        "weekly_report",
        ["account_id", "last_day"],
        unique=True,
        postgresql_where=sa.text("NOT trial"),
    )


def downgrade():
    op.execute("DELETE FROM weekly_report WHERE trial")
    op.drop_index("weekly_report_one_per_week", "weekly_report")
    op.create_unique_constraint(
        "weekly_report_account_id_last_day_key", "weekly_report", ["account_id", "last_day"]
    )
    op.drop_column("weekly_report", "trial")
