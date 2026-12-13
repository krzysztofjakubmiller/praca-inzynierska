import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import theory
from app.models import AiRequest, TheoryAnswer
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

    assert {"slug": "nierownosci-kwadratowe", "done": 1} == {
        key: notes[0][key] for key in ("slug", "done")
    }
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


def test_unreadable_answer_is_not_saved(client, account, session):
    response = client.post(
        f"/api/theory/exercises/{NOTE}/1/check", json={"answer": "trzy"}, headers=COOKIE
    )

    assert response.status_code == 422
    assert session.scalar(select(TheoryAnswer)) is None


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
