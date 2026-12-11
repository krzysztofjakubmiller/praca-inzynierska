from sqlalchemy import func, select

from app.models import Exam, SourceKind, Topic
from app.seed import seed


def count(session, model):
    return session.scalar(select(func.count()).select_from(model))


def test_seed_runs_again_without_duplicates(session):
    # Pierwszy raz skrypt uruchomił conftest przy tworzeniu bazy testowej.
    seed(session)
    session.flush()

    assert count(session, Exam) == 3
    assert count(session, SourceKind) == 10
    assert count(session, Topic) == 22 + 16 + 16


def test_august_only_in_basic_matura(session):
    exams = session.scalars(
        select(Exam.code).join(SourceKind).where(SourceKind.code == "sierpien")
    ).all()

    assert exams == ["matura-podstawowa"]


def test_topic_numbers_follow_the_phone_map(session):
    numbers = dict(
        session.execute(
            select(Topic.number, Topic.name)
            .join(Exam)
            .where(Exam.code == "matura-podstawowa", Topic.number <= 3)
        ).all()
    )

    assert numbers == {1: "Procenty", 2: "Statystyka", 3: "Logarytmy"}
