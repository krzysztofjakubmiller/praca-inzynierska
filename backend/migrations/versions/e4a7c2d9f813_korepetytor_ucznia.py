"""Korepetytor ucznia i kody, którymi uczeń się z nim łączy."""

import sqlalchemy as sa
from alembic import op

revision = "e4a7c2d9f813"
down_revision = "d5f1c07b3e96"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "account",
        sa.Column(
            "tutor_id", sa.Integer(), sa.ForeignKey("account.id", ondelete="SET NULL"), index=True
        ),
    )
    op.add_column("account", sa.Column("nickname", sa.Text()))
    op.create_table(
        "tutor_code",
        sa.Column(
            "tutor_id",
            sa.Integer(),
            sa.ForeignKey("account.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("code_hash", sa.Text(), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("tutor_code")
    op.drop_column("account", "nickname")
    op.drop_column("account", "tutor_id")
