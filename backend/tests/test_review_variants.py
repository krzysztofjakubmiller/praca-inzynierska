from datetime import timedelta

import pytest

from app import practice
from app.models import ReviewCard, Solution, Task, TaskTemplate
from app.variants import Template, render, variant_of
# account i client to fikstury: pytest szuka ich w przestrzeni nazw modułu, więc sam import wystarczy.
from tests.test_practice import COOKIE, NOW, account, add_card, client, model_reply, solve  # noqa: F401
from tests.test_task import make_task
from tests.test_variants import POWERS, powers_template


def with_template(session, review_status="sprawdzone"):
    task = make_task(session, review_status="sprawdzone", **POWERS)
    session.add(
        TaskTemplate(
            task_id=task.id,
            body=powers_template(),
            read_method="recznie",
            review_status=review_status,
            check_result={},
        )
    )
    session.flush()
    return task


def next_review(client):
    return client.get("/api/practice/reviews/matura-podstawowa/next", headers=COOKIE).json()


def test_review_shows_a_variant_that_stays_after_reload(client, account, session):
    task = with_template(session)
    add_card(session, account, task, NOW - timedelta(days=1))

    shown = next_review(client)["task"]

    assert set(shown["variant"]) == {"a", "b", "c"}
    rendered = render(Template.model_validate(powers_template()), shown["variant"])
    assert shown["content"] == rendered["content"]
    assert sorted(shown["choices"].values()) == sorted(rendered["choices"].values())
    assert next_review(client)["task"] == shown


def test_review_without_checked_template_shows_the_original(client, account, session):
    task = with_template(session, review_status="do-sprawdzenia")
    add_card(session, account, task, NOW - timedelta(days=1))

    shown = next_review(client)["task"]

    assert shown["variant"] is None
    assert shown["content"] == POWERS["content"]


def test_open_task_gets_no_variant():
    task = Task(id=1, answer_format="otwarte")
    card = ReviewCard(due=NOW)

    assert practice.review_variant(None, None, task, card) is None


def test_variant_answer_is_scored_against_the_variant_key(client, account, session):
    task = with_template(session)
    add_card(session, account, task, NOW - timedelta(days=1))
    variant = next_review(client)["task"]["variant"]
    key = variant_of(session, task, variant)["answer"]
    wrong = next(label for label in "ABCD" if label != key)

    good = solve(client, task.id, answer=key, variant=variant, mode="powtorka").json()
    bad = solve(client, task.id, answer=wrong, variant=variant, mode="powtorka").json()

    assert (good["points"], good["answer"]) == (1, key)
    assert bad["points"] == 0
    assert session.get(Solution, good["id"]).variant == variant


@pytest.mark.parametrize("variant", [{"a": 2, "b": 3, "c": 99}, {"a": 2, "b": 3}])
def test_variant_numbers_must_come_from_the_template(client, account, session, variant):
    task = with_template(session)

    response = solve(client, task.id, answer="A", variant=variant)

    assert response.status_code == 422
    assert response.json()["detail"] == ["Nie ma takiego wariantu zadania."]


def test_tutor_reads_the_numbers_the_student_sees(client, account, session, monkeypatch):
    task = with_template(session)
    add_card(session, account, task, NOW - timedelta(days=1))
    shown = next_review(client)["task"]
    described = []

    def fake_answer(task_text, messages, checked, *image):
        described.append(task_text)
        yield "Spójrz na wykładniki."
        yield model_reply("Spójrz na wykładniki.")

    monkeypatch.setattr(practice, "answer_question", fake_answer)
    client.post(
        f"/api/practice/tasks/{task.id}/question",
        json={
            "messages": [{"role": "user", "content": "Od czego zacząć?"}],
            "checked": False,
            "variant": shown["variant"],
        },
        headers=COOKIE,
    )

    assert shown["content"] in described[0]
