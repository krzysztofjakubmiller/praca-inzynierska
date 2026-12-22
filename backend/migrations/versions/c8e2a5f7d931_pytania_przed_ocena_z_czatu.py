"""Pytania Konduktora przed oceną rozwiązania opisanego na czacie."""

from alembic import op

revision = "c8e2a5f7d931"
down_revision = "b3e6a9d4c725"
branch_labels = None
depends_on = None

NAME = "ai_request_kind_valid"


def upgrade():
    op.drop_constraint(NAME, "ai_request")
    op.create_check_constraint(
        NAME,
        "ai_request",
        "kind in ('ocena', 'dopytanie', 'rozwiazanie', 'pytanie', 'ocena-trudnosci')",
    )


def downgrade():
    op.execute("delete from ai_request where kind = 'dopytanie'")
    op.drop_constraint(NAME, "ai_request")
    op.create_check_constraint(
        NAME, "ai_request", "kind in ('ocena', 'rozwiazanie', 'pytanie', 'ocena-trudnosci')"
    )
