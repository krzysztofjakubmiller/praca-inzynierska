"""Termin pracy domowej to sam dzień, bez godziny."""

from alembic import op

revision = "d9f1b7c4e263"
down_revision = "c8e2a5f7d931"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "alter table homework alter column due_at type date"
        " using (due_at at time zone 'Europe/Warsaw')::date"
    )


def downgrade():
    op.execute(
        "alter table homework alter column due_at type timestamptz"
        " using due_at::timestamp at time zone 'Europe/Warsaw'"
    )
