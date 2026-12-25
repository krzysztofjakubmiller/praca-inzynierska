"""Kiedy kto korzystał z aplikacji, w odcinkach po 10 minut."""

import sqlalchemy as sa
from alembic import op

revision = "e9b4c6a2d815"
down_revision = "d5a9c3e7b148"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "visit",
        sa.Column(
            "account_id",
            sa.Integer(),
            sa.ForeignKey("account.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("slot", sa.DateTime(timezone=True), primary_key=True),
    )
    # Wcześniejsze dni odtworzone z tego, co i tak ma zapisaną godzinę.
    op.execute(
        """
        insert into visit (account_id, slot)
        select distinct account_id, date_bin('10 minutes', moment, timestamptz '2000-01-01 00:00+00')
        from (
            select account_id, created_at as moment from solution
            union all select account_id, created_at from ai_request
            union all select account_id, created_at from theory_answer
            union all select account_id, created_at from login_session
            union all select account_id, started_at from sheet_attempt
            union all select account_id, finished_at from sheet_attempt
        ) as earlier
        where account_id is not null and moment is not null
        """
    )


def downgrade():
    op.drop_table("visit")
