import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import theory
from app.models import AiRequest, TheoryAnswer, Topic
from app.seed import TOPICS
from tests.test_practice import COOKIE, account, client, model_reply, sse_events  # noqa: F401

NOTE = "matura-podstawowa/funkcja-kwadratowa/nierownosci-kwadratowe"


@pytest.mark.parametrize(
    "path", sorted(theory.THEORY.glob("*/*/*.toml")), ids=lambda path: path.stem
)
def test_every_note_file_is_valid(path):
    assert theory.note_problems(theory.read_note(path)) == []


def test_topic_lists_its_notes_with_done_exercises(client, account, session):
    session.add(TheoryAnswer(account_id=account.id, exercise_key=f"{NOTE}/1", answer="x", correct=True))
    session.add(TheoryAnswer(account_id=account.id, exercise_key=f"{NOTE}/2", answer="x", correct=False))
    session.flush()

    notes = client.get("/api/theory/matura-podstawowa/funkcja-kwadratowa", headers=COOKIE).json()

    assert {note["slug"]: note["done"] for note in notes}["nierownosci-kwadratowe"] == 1
    assert client.get("/api/theory/matura-podstawowa/brak", headers=COOKIE).json() == []


def test_note_shows_the_answer_only_after_a_correct_check(client, account):
    first = client.get(f"/api/theory/{NOTE}", headers=COOKIE).json()["exercises"][0]
    wrong = client.post(
        f"/api/theory/exercises/{NOTE}/1/check", json={"answer": "(3; 8)"}, headers=COOKIE
    ).json()
    right = client.post(
        f"/api/theory/exercises/{NOTE}/1/check", json={"answer": "3<x<7"}, headers=COOKIE
    ).json()
    again = client.get(f"/api/theory/{NOTE}", headers=COOKIE).json()["exercises"][0]

    assert first["answer"] is None and first["steps"]
    assert wrong == {"correct": False, "answer": None}
    assert right["correct"] and again["answer"] == right["answer"]


def test_note_pairs_examples_with_exercises(client, account):
    note = client.get(
        "/api/theory/matura-podstawowa/wykresy/przesuniecie-wykresu", headers=COOKIE
    ).json()
    first = note["practice"][0]

    assert first["example"]["figure"]["graphs"] and first["example"]["steps"]
    assert first["items"][1] == {
        "content": "o $3$ jednostki w lewo",
        "solution": "$p=-3$, $q=0$: $y=f(x+3)$",
    }


def test_exercise_comes_with_a_solved_example(client, account):
    note = client.get("/api/theory/matura-podstawowa/dowody-algebra/dowody", headers=COOKIE).json()

    assert all(exercise["title"] and exercise["example"]["steps"] for exercise in note["exercises"])


def test_extended_exam_shares_notes_and_progress_with_the_basic_one(client, account, session):
    session.add(TheoryAnswer(account_id=account.id, exercise_key=f"{NOTE}/1", answer="x", correct=True))
    session.flush()

    topics = client.get("/api/theory/matura-rozszerzona", headers=COOKIE).json()
    notes = {item["topic"]: {note["slug"]: note for note in item["notes"]} for item in topics}
    shared = client.get(
        "/api/theory/matura-rozszerzona/funkcja-kwadratowa/nierownosci-kwadratowe", headers=COOKIE
    ).json()

    assert notes["funkcja-kwadratowa"]["nierownosci-kwadratowe"]["done"] == 1
    assert shared["exercises"][0]["key"] == f"{NOTE}/1" and shared["exercises"][0]["answer"]


def test_e8_gets_shared_basics_without_matura_ones(client, account):
    topics = client.get("/api/theory/e8", headers=COOKIE).json()
    basics = next(item for item in topics if item["topic"] == "fundamenty")
    slugs = {note["slug"] for note in basics["notes"]}

    assert "ulamki" in slugs and "wektor" not in slugs


# Po zmianie kodu tematu folder ze starą nazwą znika z mapy, a uczeń nie widzi notatki.
@pytest.mark.parametrize("exam", TOPICS)
def test_note_folders_are_named_after_topics(exam):
    folders = {folder.name for folder in (theory.THEORY / exam).glob("*")}
    known = {"fundamenty"} | set(TOPICS[exam])
    if exam == "matura-rozszerzona":
        known |= set(TOPICS["matura-podstawowa"])
    assert folders <= known


# Notatka jest wskazywana nazwą w obrębie tematu, więc rozszerzenie nie może powtórzyć nazwy
# z podstawy.
@pytest.mark.parametrize("exam", ["matura-podstawowa", "matura-rozszerzona", "e8"])
def test_note_names_do_not_repeat_within_a_topic(exam):
    for topic in theory.exam_topics(exam):
        slugs = [theory.slug_of(key) for key, _ in theory.topic_notes(exam, topic)]
        assert len(slugs) == len(set(slugs))


def test_tutor_gets_links_to_notes_of_the_exam():
    charts = Topic(code="wykresy", name="Wykresy")
    basic = theory.notes_for_tutor("matura-podstawowa", charts)

    assert "(notatka:wykresy/przesuniecie-wykresu)" in basic
    assert "(notatka:fundamenty/ulamki)" in basic
    assert "Temat zadania: Wykresy. Notatki z tego tematu" in basic
    assert "Osobnej notatki z tego tematu nie ma." in theory.notes_for_tutor("e8", charts)
    assert "wykresy/" not in theory.notes_for_tutor("e8", charts)


def test_unreadable_answer_is_not_saved(client, account, session):
    response = client.post(
        f"/api/theory/exercises/{NOTE}/1/check", json={"answer": "trzy"}, headers=COOKIE
    )

    assert response.status_code == 422
    assert session.scalar(select(TheoryAnswer)) is None


@pytest.mark.parametrize("exam", ["brak", "%2E%2E", "..%5Capp"])
def test_unknown_exam_is_not_found(client, exam):
    for path in (exam, f"{exam}/funkcja-kwadratowa", f"{exam}/funkcja-kwadratowa/brak"):
        assert client.get(f"/api/theory/{path}").status_code == 404


def test_unknown_exercise_is_not_found(client, account):
    for key in (f"{NOTE}/99", f"{NOTE}/x", "matura-podstawowa/funkcja-kwadratowa/brak/1"):
        response = client.post(
            f"/api/theory/exercises/{key}/check", json={"answer": "1"}, headers=COOKIE
        )
        assert response.status_code == 404


def test_exercise_question_gets_note_steps_and_earlier_answers(
    client, account, session, monkeypatch
):
    session.add(TheoryAnswer(account_id=account.id, exercise_key=f"{NOTE}/1", answer="(3; 8)", correct=False))
    session.flush()

    def fake_answer(task, messages, checked, *image):
        assert "Rozwiązanie z notatki krok po kroku" in task and "(3; 8) (źle)" in task
        assert "Zasady oceniania" not in task and not checked
        yield model_reply("Spójrz jeszcze raz na drugie miejsce zerowe.")

    monkeypatch.setattr(theory, "answer_exercise_question", fake_answer)
    response = client.post(
        f"/api/theory/exercises/{NOTE}/1/question",
        json={"messages": [{"role": "user", "content": "Gdzie błąd?"}], "checked": False},
        headers=COOKIE,
    )

    request = session.scalar(select(AiRequest))
    assert sse_events(response)[-1] == ("done", {"request_id": request.id})
    assert (request.task_id, request.exercise_key) == (None, f"{NOTE}/1")


def test_ai_request_points_to_a_task_or_an_exercise(session, account):
    session.add(
        AiRequest(
            account_id=account.id,
            kind="pytanie",
            reply="",
            model="model",
            failed_models=[],
            prompt_version=1,
            input_tokens=0,
            output_tokens=0,
            seconds=0,
        )
    )
    with pytest.raises(IntegrityError):
        session.flush()


def test_guest_opens_only_example_notes(client, session):
    topics = client.get("/api/theory/matura-podstawowa").json()
    open_notes = {note["slug"] for item in topics for note in item["notes"] if note["open"]}

    assert open_notes == {"ulamki", "nierownosci-kwadratowe", "trojkaty-szczegolne"}
    assert client.get(f"/api/theory/{NOTE}").status_code == 200
    assert client.get("/api/theory/matura-podstawowa/logarytmy/logarytmy").status_code == 401


def test_every_open_note_exists():
    keys = {
        key
        for exam in ("e8", "matura-rozszerzona")
        for topic in theory.exam_topics(exam)
        for key, _ in theory.topic_notes(exam, topic)
    }
    assert theory.OPEN_NOTES <= keys


def test_guest_checks_exercises_without_saving(client, session):
    right = client.post(f"/api/theory/exercises/{NOTE}/1/check", json={"answer": "3<x<7"})
    closed = client.post(
        "/api/theory/exercises/matura-podstawowa/logarytmy/logarytmy/1/check", json={"answer": "2"}
    )

    assert right.json()["correct"] and closed.status_code == 401
    assert session.scalars(select(TheoryAnswer)).all() == []
