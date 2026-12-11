import pytest
from sqlalchemy import create_engine, func, select

from app import seed as seed_module
from app.models import Exam, SourceKind, Task, TaskFilter, Topic, TopicFilter
from app.seed import seed
from tests.conftest import LOCAL_DATABASE_URL
from tests.test_task import make_task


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


def test_filters_follow_the_filters_file(session, monkeypatch):
    task = make_task(session)
    other = make_task(session, number=6)
    monkeypatch.setattr(
        seed_module, "FILTERS", {"matura-podstawowa": {"logarytmy": {"wzory": ("Wzory", [task.id])}}}
    )
    seed(session)
    seed(session)
    monkeypatch.setattr(
        seed_module,
        "FILTERS",
        {"matura-podstawowa": {"logarytmy": {"wzory": ("Wzory", [other.id, 999999])}}},
    )
    seed(session)
    session.flush()

    assert session.scalars(select(TopicFilter.name)).all() == ["Wzory"]
    assert session.scalars(select(TaskFilter.task_id)).all() == [other.id]


def test_filter_with_task_from_another_topic_is_rejected(session, monkeypatch):
    task = make_task(session)
    monkeypatch.setattr(
        seed_module, "FILTERS", {"matura-podstawowa": {"potegi": {"wzory": ("Wzory", [task.id])}}}
    )

    with pytest.raises(ValueError, match="nie należą do tematu potegi"):
        seed(session)


def test_filters_file_matches_local_tasks():
    # Baza testowa nie ma zadań, więc id z pliku filtrów sprawdza się w bazie lokalnej.
    # Literówka w id albo przeniesienie zadania do innego tematu wychodzi od razu.
    local = create_engine(LOCAL_DATABASE_URL)
    with local.connect() as connection:
        rows = connection.execute(
            select(Task.id, Exam.code, Topic.code)
            .join(Exam, Task.exam_id == Exam.id)
            .join(Topic, Task.topic_id == Topic.id)
        ).all()
    local.dispose()
    place = {task_id: (exam, topic) for task_id, exam, topic in rows}

    wrong = [
        (task_id, exam, topic, place.get(task_id))
        for exam, topics in seed_module.FILTERS.items()
        for topic, filters in topics.items()
        for _, task_ids in filters.values()
        for task_id in task_ids
        if place.get(task_id) != (exam, topic)
    ]
    assert wrong == []
