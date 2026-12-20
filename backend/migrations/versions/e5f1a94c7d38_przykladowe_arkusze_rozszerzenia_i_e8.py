"""Przykładowe prawie skończone arkusze rozszerzenia i E8 na koncie testowym."""

from datetime import UTC, date, datetime, timedelta

import sqlalchemy as sa
from alembic import op
from sqlalchemy.orm import Session

revision = "e5f1a94c7d38"
down_revision = "c3e8b51f7a26"
branch_labels = None
depends_on = None

# Data założenia konta, bo w innej bazie ten numer może mieć ktoś inny.
ACCOUNT, CREATED = 5, date(2026, 10, 21)

# Numer zadania: odpowiedź (litery albo lista wyników), sekundy, punkty programu i własna ocena
# ucznia. Ostatnie zadanie każdego arkusza zostaje bez odpowiedzi.
SHEETS = {
    "matura-rozszerzona": {
        (1, None): ([r"25\%"], 320, 2, None),
        (2, None): ([], 840, 0, 2),
        (3, None): ([r"45^\circ"], 610, 3, None),
        (4, None): ([r"\frac{6}{25}"], 900, 0, 1),
        (5, None): ([r"(-\infty,-10)\cup(-\frac{2}{3},+\infty)"], 760, 4, None),
        (6, None): (["27"], 980, 0, 2),
        (7, None): ([], 690, 0, 4),
        (8, None): (
            [
                r"(\frac{16}{5};-\frac{13}{5})",
                "(-1;-2)",
                r"(\frac{2}{5};-\frac{11}{5})",
            ],
            780, 5, None,
        ),
        (9, None): (
            [r"-\frac{2\pi}{3};-\frac{\pi}{6};\frac{\pi}{3};\frac{5\pi}{6}"], 870, 5, None
        ),
        (10, None): (["846"], 960, 0, 3),
        (11, None): ([r"(-8,-3)\cup\left(1,\frac{3}{2}\right]"], 1150, 6, None),
        (12, 1): ([], 540, 0, 2),
    },
    "e8": {
        (1, None): ("BD", 110, 1, None),
        (2, None): ("C", 75, 1, None),
        (3, None): ("B", 90, 1, None),
        (4, None): ("BC", 140, 1, None),
        (5, None): ("A", 60, 1, None),
        (6, None): ("C", 290, 0, None),
        (7, None): ("FF", 170, 1, None),
        (8, None): ("D", 120, 1, None),
        (9, None): ("B", 105, 1, None),
        (10, None): ("D", 95, 1, None),
        (11, None): ("PF", 310, 0, None),
        (12, None): ("FP", 180, 1, None),
        (13, None): ("A", 130, 1, None),
        (14, None): ("C", 150, 1, None),
        (15, None): ("D", 115, 1, None),
        (16, None): ([r"\frac{1}{10}"], 400, 2, None),
        (17, None): (["42", "14", "70"], 560, 3, None),
        (18, None): (["75", "132", "105"], 430, 2, None),
        (19, None): (["6"], 480, 2, None),
        (20, None): (["95"], 740, 0, 2),
    },
}


def upgrade():
    from app.models import SheetAttempt, Solution
    from app.sheets import sheet_minutes, sheet_tasks

    db = op.get_bind()
    created = db.scalar(sa.text("SELECT created_at FROM account WHERE id = :id"), {"id": ACCOUNT})
    if created is None or created.astimezone(UTC).date() != CREATED:
        return

    session = Session(bind=db)
    for exam, answers in SHEETS.items():
        source, tasks = sheet_tasks(session, exam, "maj-2025-5-2023")
        solved = {
            task.id: answers[task.number, task.subnumber]
            for task in tasks
            if (task.number, task.subnumber) in answers
        }
        moment = datetime.now(UTC) - timedelta(seconds=sum(row[1] for row in solved.values()))
        attempt = SheetAttempt(
            account_id=ACCOUNT,
            exam_id=source.exam_id,
            source_kind_id=source.id,
            year=2025,
            month=5,
            formula=2023,
            minutes=sheet_minutes(exam, sum(task.max_points for task in tasks)),
            started_at=moment,
            paused_seconds=0,
            manual_points={
                str(task_id): {"uczen": own}
                for task_id, (_, _, _, own) in solved.items()
                if own is not None
            },
        )
        session.add(attempt)
        session.flush()
        for task_id, (answer, seconds, points, _) in solved.items():
            moment += timedelta(seconds=seconds)
            closed = isinstance(answer, str)
            session.add(
                Solution(
                    account_id=ACCOUNT,
                    task_id=task_id,
                    mode="arkusz",
                    answer=answer if closed else None,
                    points=points,
                    open_answer=None if closed else {
                        "answers": answer,
                        "checked": "program" if answer else "bez-oceny",
                    },
                    sheet_attempt_id=attempt.id,
                    seconds=seconds,
                    created_at=moment,
                )
            )
        session.flush()


def downgrade():
    pass
