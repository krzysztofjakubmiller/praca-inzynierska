"""numer tematu

Revision ID: e5b8c2d4f7a1
Revises: d7f2a9c4e1b3
Create Date: 2026-12-11 12:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'e5b8c2d4f7a1'
down_revision: Union[str, Sequence[str], None] = 'd7f2a9c4e1b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Numery według mapy na telefonie w dniu migracji, tak samo jak kolejność w app/seed.py.
# Migracja ma własną kopię, bo późniejsze zmiany seeda nie mogą jej zmieniać.
NUMBERS = {
    'matura-podstawowa': [
        'procenty', 'statystyka', 'logarytmy', 'potegi', 'kombinatoryka',
        'rachunek-prawdopodobienstwa', 'algebra', 'dowody-algebra', 'rownania-nierownosci',
        'wykresy', 'wielomiany', 'wartosc-bezwzgledna', 'funkcja-liniowa', 'uklad-rownan',
        'geometria-analityczna', 'ciagi', 'trygonometria', 'funkcja-kwadratowa', 'planimetria',
        'optymalizacja', 'stereometria', 'inne-funkcje',
    ],
    'matura-rozszerzona': [
        'trygonometria', 'wartosc-bezwzgledna', 'wzory-vieta', 'funkcja-wykladnicza', 'logarytmy',
        'kombinatoryka', 'dowody-algebra', 'rachunek-prawdopodobienstwa', 'ciagi',
        'nieskonczonosc-w-ciagach', 'granice', 'geometria-analityczna', 'pochodna',
        'optymalizacja', 'planimetria', 'stereometria',
    ],
    'e8': [
        'katy-i-symetria', 'dlugosci-i-obwody', 'os-i-uklad-wspolrzednych', 'pierwiastki', 'pola',
        'wyrazenia-i-wzory', 'bryly', 'rownania-i-zadania-tekstowe', 'potegi', 'ulamki',
        'cyfry-podzielnosc', 'czas-predkosc-skala', 'procenty-i-ceny',
        'liczenie-i-prawdopodobienstwo', 'proporcje', 'dane-i-srednia',
    ],
}


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('topic', sa.Column('number', sa.SmallInteger(), nullable=True))
    for exam, codes in NUMBERS.items():
        for number, code in enumerate(codes, start=1):
            op.execute(
                sa.text(
                    'update topic set number = :number from exam '
                    'where exam.id = topic.exam_id and exam.code = :exam and topic.code = :code'
                ).bindparams(number=number, exam=exam, code=code)
            )
    op.alter_column('topic', 'number', nullable=False)
    op.create_unique_constraint('topic_exam_id_number_key', 'topic', ['exam_id', 'number'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('topic_exam_id_number_key', 'topic', type_='unique')
    op.drop_column('topic', 'number')
