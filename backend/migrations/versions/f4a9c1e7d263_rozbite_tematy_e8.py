"""rozbite tematy e8

Revision ID: f4a9c1e7d263
Revises: b7e4d1a95c36
Create Date: 2026-12-22 02:30:00.000000

"""
import json
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'f4a9c1e7d263'
down_revision: Union[str, Sequence[str], None] = 'b7e4d1a95c36'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Dawny temat zostaje pierwszą połówką pod nowym kodem i zachowuje swój numer.
RENAMED = [
    ("cyfry-podzielnosc", "Cyfry i podzielność", "podzielnosc", "Podzielność"),
    ("os-i-uklad-wspolrzednych", "Oś i układ współrzędnych", "os-liczbowa", "Oś liczbowa"),
    ("wyrazenia-i-wzory", "Wyrażenia i wzory", "wyrazenia", "Wyrażenia"),
    ("dane-i-srednia", "Dane i średnia", "diagramy-i-tabele", "Diagramy i tabele"),
    (
        "liczenie-i-prawdopodobienstwo", "Liczenie i prawdopodobieństwo",
        "prawdopodobienstwo", "Prawdopodobieństwo",
    ),
]
NEW = [
    (17, "uklad-wspolrzednych", "Układ współrzędnych"),
    (18, "wzory", "Wzory"),
    (19, "srednia", "Średnia"),
    (20, "liczenie", "Liczenie"),
]
# Skąd, dokąd i które zadania.
MOVED = [
    (
        "os-liczbowa", "uklad-wspolrzednych",
        [1243, 1328, 1343, 1362, 1402, 1483, 1502, 1516, 1540, 1605],
    ),
    ("wyrazenia", "wzory", [1267, 1301, 1430, 1449, 1450, 1493, 1508, 1523, 1569]),
    (
        "diagramy-i-tabele", "srednia",
        [1322, 1340, 1396, 1438, 1480, 1498, 1514, 1536, 1573, 1589, 1601, 1743],
    ),
    ("podzielnosc", "liczenie", [1233, 1392, 1452, 1599]),
    ("prawdopodobienstwo", "liczenie", [1242, 1292, 1361, 1417, 1604]),
]


def rename(old: str, code: str, name: str) -> None:
    op.get_bind().execute(
        sa.text(
            "update topic set code = :code, name = :name from exam"
            " where exam.id = topic.exam_id and exam.code = 'e8' and topic.code = :old"
        ),
        {"old": old, "code": code, "name": name},
    )


def move(topic: str, tasks: list[int]) -> None:
    op.get_bind().execute(
        sa.text(
            "update task set topic_id = topic.id from topic, exam"
            " where exam.id = topic.exam_id and exam.code = 'e8' and topic.code = :topic"
            " and task.exam_id = exam.id and task.id = any(:tasks)"
        ),
        {"topic": topic, "tasks": tasks},
    )


# Zapisany arkusz ma własną kopię zadań razem z kodem, nazwą i numerem tematu.
def update_compositions() -> None:
    connection = op.get_bind()
    topics = {
        task_id: (code, name, number)
        for task_id, code, name, number in connection.execute(
            sa.text(
                "select task.id, topic.code, topic.name, topic.number from task"
                " join topic on topic.id = task.topic_id"
                " join exam on exam.id = task.exam_id where exam.code = 'e8'"
            )
        )
    }
    compositions = connection.execute(
        sa.text(
            "select id, editions from sheet_composition"
            " where exam = 'e8' and editions is not null"
        )
    ).all()
    for composition_id, editions in compositions:
        for items in editions.values():
            for item in items:
                task = item["task"]
                if task["id"] in topics:
                    code, name, number = topics[task["id"]]
                    task.update(topic=code, topic_name=name, topic_number=number)
        connection.execute(
            sa.text("update sheet_composition set editions = cast(:editions as jsonb) where id = :id"),
            {"id": composition_id, "editions": json.dumps(editions, ensure_ascii=False)},
        )


def upgrade() -> None:
    for old, _, code, name in RENAMED:
        rename(old, code, name)
    for number, code, name in NEW:
        op.get_bind().execute(
            sa.text(
                "insert into topic (exam_id, code, name, number)"
                " select id, :code, :name, :number from exam where code = 'e8'"
            ),
            {"code": code, "name": name, "number": number},
        )
    for _, target, tasks in MOVED:
        move(target, tasks)
    update_compositions()


def downgrade() -> None:
    for source, _, tasks in MOVED:
        move(source, tasks)
    op.get_bind().execute(
        sa.text(
            "delete from topic using exam where exam.id = topic.exam_id"
            " and exam.code = 'e8' and topic.code = any(:codes)"
        ),
        {"codes": [code for _, code, _ in NEW]},
    )
    for code, name, new, _ in RENAMED:
        rename(new, code, name)
    update_compositions()
