"""Przykładowy prawie skończony arkusz podstawy na koncie testowym."""

from datetime import UTC, date, datetime, timedelta

import sqlalchemy as sa
from alembic import op
from sqlalchemy.orm import Session

revision = "c3e8b51f7a26"
down_revision = "a7d13e5c90f4"
branch_labels = None
depends_on = None

# Data założenia konta, bo w innej bazie ten numer może mieć ktoś inny.
ACCOUNT, CREATED = 5, date(2026, 10, 21)

# Numer zadania: zaznaczona odpowiedź, sekundy, punkty.
CLOSED = {
    (1, None): ("B", 75, 1),
    (2, None): ("B", 130, 1),
    (3, None): ("A", 95, 1),
    (4, None): ("C", 160, 1),
    (6, None): ("B", 340, 0),
    (7, None): ("A", 110, 1),
    (8, None): ("C", 85, 1),
    (12, 2): ("A", 60, 1),
    (13, None): ("C", 150, 1),
    (14, 1): ("D", 120, 1),
    (14, 2): ("PF", 210, 0),
    (16, None): ("B", 175, 1),
    (17, None): ("C", 140, 1),
    (18, 1): ("D", 165, 1),
    (18, 2): ("A", 190, 1),
    (19, None): ("A", 420, 0),
    (20, None): ("B", 135, 1),
    (21, None): ("FP", 200, 1),
    (22, None): ("D", 390, 0),
    (23, None): ("B", 90, 1),
    (24, None): ("B", 125, 1),
    (26, None): ("A", 180, 1),
    (27, None): ("A", 155, 1),
    (28, None): ("B", 310, 0),
    (29, None): ("C", 105, 1),
}

# Numer zadania: wpisane wyniki, sekundy, punkty programu i własna ocena ucznia.
# Zadania 30 i 31 zostają bez odpowiedzi.
OPEN = {
    (5, None): ([], 780, 0, 1),
    (9, None): (["735000"], 560, 2, None),
    (10, None): ([r"\left(\frac{1}{3},\frac{3}{2}\right)"], 430, 2, None),
    (11, None): ([r"[-4,4)", r"(-3,3]", r"[-4,3)", r"[-2,4]"], 620, 3, None),
    (12, 1): ([r"-\frac{1}{3}(x-3)^2+6"], 480, 2, None),
    (12, 3): (["6"], 70, 1, None),
    (15, None): (["2"], 900, 0, 1),
    (25, None): ([r"64\pi"], 740, 3, None),
}


def upgrade():
    from app.models import SheetAttempt, Solution
    from app.sheets import sheet_tasks

    db = op.get_bind()
    created = db.scalar(sa.text("SELECT created_at FROM account WHERE id = :id"), {"id": ACCOUNT})
    if created is None or created.astimezone(UTC).date() != CREATED:
        return

    session = Session(bind=db)
    source, tasks = sheet_tasks(session, "matura-podstawowa", "maj-2025-5-2023")
    seconds = sum(row[1] for row in [*CLOSED.values(), *OPEN.values()])
    moment = datetime.now(UTC) - timedelta(seconds=seconds)
    attempt = SheetAttempt(
        account_id=ACCOUNT,
        exam_id=source.exam_id,
        source_kind_id=source.id,
        year=2025,
        month=5,
        formula=2023,
        minutes=180,
        started_at=moment,
        paused_seconds=0,
        manual_points={
            str(task.id): {"uczen": OPEN[task.number, task.subnumber][3]}
            for task in tasks
            if OPEN.get((task.number, task.subnumber), (None,))[-1] is not None
        },
    )
    session.add(attempt)
    session.flush()
    for task in tasks:
        number = (task.number, task.subnumber)
        answer = open_answer = None
        if number in CLOSED:
            answer, seconds, points = CLOSED[number]
        elif number in OPEN:
            answers, seconds, points, _ = OPEN[number]
            open_answer = {
                "answers": answers,
                "checked": "program" if answers else "bez-oceny",
            }
        else:
            continue
        moment += timedelta(seconds=seconds)
        session.add(
            Solution(
                account_id=ACCOUNT,
                task_id=task.id,
                mode="arkusz",
                answer=answer,
                points=points,
                open_answer=open_answer,
                sheet_attempt_id=attempt.id,
                seconds=seconds,
                created_at=moment,
            )
        )
    session.flush()


def downgrade():
    pass
