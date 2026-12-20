"""Przykładowy zaczęty arkusz rozszerzenia na koncie testowym."""

from datetime import UTC, date, datetime, timedelta

import sqlalchemy as sa
from alembic import op
from sqlalchemy.orm import Session

revision = "a7d13e5c90f4"
down_revision = "f2a8c6d41b90"
branch_labels = None
depends_on = None

# Data założenia konta, bo w innej bazie ten numer może mieć ktoś inny.
ACCOUNT, CREATED = 5, date(2026, 10, 21)

# Numer zadania: wpisane wyniki, minuty, punkty programu i własna ocena ucznia.
# Zadanie 12.2 zostaje bez odpowiedzi.
ANSWERS = {
    (1, None): ([r"\frac{1}{3}"], 5, 2, None),
    (2, None): ([r"\frac{1}{28}"], 9, 3, None),
    (3, None): ([], 11, 0, 3),
    (4, None): ([], 16, 0, 1),
    (5, None): ([r"(-\infty,-5)\cup(-1,3)\cup(3,+\infty)"], 14, 4, None),
    (6, None): (["-1026168"], 8, 4, None),
    (7, None): ([r"x=\frac{\pi k}{2}"], 19, 0, None),
    (8, None): ([r"3\sqrt{6}", r"\frac{5}{7}"], 13, 0, 2),
    (9, None): (
        [r"\left(x-\frac{6}{5}\right)^2+\left(y+\frac{3}{5}\right)^2=\frac{16}{5}"], 17, 5, None
    ),
    (10, None): ([r"(2,+\infty)"], 12, 0, None),
    (11, None): (["5", "6", r"15\sqrt{3}"], 21, 0, 4),
    (12, 1): ([], 10, 0, 2),
}


def upgrade():
    from app.models import SheetAttempt, Solution
    from app.sheets import sheet_tasks

    db = op.get_bind()
    created = db.scalar(sa.text("SELECT created_at FROM account WHERE id = :id"), {"id": ACCOUNT})
    if created is None or created.astimezone(UTC).date() != CREATED:
        return

    session = Session(bind=db)
    source, tasks = sheet_tasks(session, "matura-rozszerzona", "maj-2026-5-2023")
    by_number = {(task.number, task.subnumber): task for task in tasks}
    moment = datetime.now(UTC) - timedelta(minutes=sum(row[1] for row in ANSWERS.values()))
    attempt = SheetAttempt(
        account_id=ACCOUNT,
        exam_id=source.exam_id,
        source_kind_id=source.id,
        year=2026,
        month=5,
        formula=2023,
        minutes=180,
        started_at=moment,
        paused_seconds=0,
        manual_points={
            str(by_number[number].id): {"uczen": own}
            for number, (_, _, _, own) in ANSWERS.items()
            if own is not None
        },
    )
    session.add(attempt)
    session.flush()
    for number, (answers, minutes, points, _) in ANSWERS.items():
        moment += timedelta(minutes=minutes)
        session.add(
            Solution(
                account_id=ACCOUNT,
                task_id=by_number[number].id,
                mode="arkusz",
                points=points,
                open_answer={
                    "answers": answers,
                    "checked": "program" if answers else "bez-oceny",
                },
                sheet_attempt_id=attempt.id,
                seconds=minutes * 60,
                created_at=moment,
            )
        )
    session.flush()


def downgrade():
    pass
