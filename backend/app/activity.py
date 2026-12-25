from collections import defaultdict
from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.access import require_admin
from app.db import get_session
from app.models import Account, SheetAttempt, Solution, Task, Visit
from app.profile import CORRECTED_POINTS, polish_day

router = APIRouter(prefix="/api/panel/activity", dependencies=[Depends(require_admin)])

SLOT = timedelta(minutes=10)
# Krótsza przerwa nie kończy wizyty: uczeń mógł wtedy liczyć na kartce.
BREAK = timedelta(minutes=30)


# Wizyty z jednego dnia. slots to początki odcinków po 10 minut, tasks to liczba zadań w odcinku.
def visits(slots: list[datetime], tasks: dict[datetime, int]) -> list[dict]:
    found = []
    for slot in sorted(slots):
        if found and slot - found[-1]["end"] <= BREAK:
            found[-1]["end"] = slot + SLOT
            found[-1]["tasks"] += tasks.get(slot, 0)
        else:
            found.append({"start": slot, "end": slot + SLOT, "tasks": tasks.get(slot, 0)})
    return [
        {"start": f"{row['start']:%H:%M}", "end": f"{row['end']:%H:%M}", "tasks": row["tasks"]}
        for row in found
    ]


# Kto kiedy był w aplikacji i ile zadań wtedy zrobił, od ostatnio widzianych. Godziny są polskie.
def activity(session: Session, people: list[Account], first: date, last: date) -> list[dict]:
    if first > last:
        raise HTTPException(status_code=422, detail=["Data „od” jest późniejsza niż „do”."])
    ids = [account.id for account in people]
    last_seen = dict(
        session.execute(
            select(Visit.account_id, func.max(Visit.slot))
            .where(Visit.account_id.in_(ids))
            .group_by(Visit.account_id)
        ).all()
    )
    slots = defaultdict(set)
    seen = session.execute(
        select(Visit.account_id, func.timezone("Europe/Warsaw", Visit.slot)).where(
            Visit.account_id.in_(ids), polish_day(Visit.slot).between(first, last)
        )
    )
    for account_id, slot in seen:
        slots[account_id].add(slot)
    solved = session.execute(
        select(
            Solution.account_id,
            func.timezone("Europe/Warsaw", Solution.created_at),
            CORRECTED_POINTS == Task.max_points,
        )
        .join(Task, Task.id == Solution.task_id)
        .outerjoin(SheetAttempt, SheetAttempt.id == Solution.sheet_attempt_id)
        .where(Solution.account_id.in_(ids), polish_day(Solution.created_at).between(first, last))
    )
    tasks = defaultdict(lambda: defaultdict(int))
    correct = defaultdict(lambda: defaultdict(int))
    for account_id, moment, good in solved:
        slot = moment.replace(minute=moment.minute // 10 * 10, second=0, microsecond=0)
        slots[account_id].add(slot)
        tasks[account_id][slot] += 1
        correct[account_id][slot.date()] += good

    def summary(account: Account) -> dict:
        by_day = defaultdict(list)
        for slot in slots[account.id]:
            by_day[slot.date()].append(slot)
        days = [
            {
                "day": day.isoformat(),
                "minutes": len(by_day[day]) * 10,
                "tasks": sum(tasks[account.id][slot] for slot in by_day[day]),
                "correct": correct[account.id][day],
                "visits": visits(by_day[day], tasks[account.id]),
            }
            for day in sorted(by_day, reverse=True)
        ]
        return {
            "id": account.id,
            "label": account.label,
            "last_seen": last_seen.get(account.id),
            "minutes": sum(day["minutes"] for day in days),
            "tasks": sum(day["tasks"] for day in days),
            "correct": sum(day["correct"] for day in days),
            "days": days,
        }

    never = datetime.min.replace(tzinfo=UTC)
    people = sorted(people, key=lambda account: last_seen.get(account.id, never), reverse=True)
    return [summary(account) for account in people]


@router.get("")
def everyone(first: date, last: date, session: Session = Depends(get_session)):
    return activity(session, session.scalars(select(Account)).all(), first, last)
