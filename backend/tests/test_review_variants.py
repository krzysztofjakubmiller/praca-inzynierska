from datetime import timedelta

import pytest
from sqlalchemy import select

from app import practice
from app.grading import Grade
from app.import_templates import import_templates
from app.models import Solution, TaskTemplate, Topic
from app.variants import Template, render, variant_of
# account i client to fikstury: pytest szuka ich w przestrzeni nazw modułu, więc sam import wystarczy.
from tests.test_practice import COOKIE, NOW, account, add_card, client, model_reply, solve  # noqa: F401
from tests.test_task import make_task
from tests.test_variants import POWERS, open_task, open_template, powers_template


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


# Oryginał jest już zrobiony, więc w powtórce przychodzi wariant.
def add_review(session, account, task):
    session.add(Solution(account_id=account.id, task_id=task.id, mode="cwiczenie", points=1))
    add_card(session, account, task, NOW - timedelta(days=1))


def next_review(client):
    return client.get("/api/practice/reviews/matura-podstawowa/next", headers=COOKIE).json()


def test_review_shows_a_variant_that_stays_after_reload(client, account, session):
    task = with_template(session)
    add_review(session, account, task)

    shown = next_review(client)["task"]

    assert set(shown["variant"]) == {"a", "b", "c"}
    rendered = render(Template.model_validate(powers_template()), shown["variant"])
    assert shown["content"] == rendered["content"]
    assert sorted(shown["choices"].values()) == sorted(rendered["choices"].values())
    assert next_review(client)["task"] == shown


def test_review_without_checked_template_shows_the_original(client, account, session):
    task = with_template(session, review_status="do-sprawdzenia")
    add_review(session, account, task)

    shown = next_review(client)["task"]

    assert shown["variant"] is None
    assert shown["content"] == POWERS["content"]


def test_open_task_is_the_original_at_first_and_a_variant_in_review(client, account, session):
    task = open_with_template(session)
    topic = session.get(Topic, task.topic_id).code
    first = client.get(
        f"/api/practice/topic/matura-podstawowa/{topic}/next", headers=COOKIE
    ).json()["task"]
    add_review(session, account, task)

    shown = next_review(client)["task"]

    assert (first["id"], first["variant"]) == (task.id, None)
    assert set(shown["variant"]) == set(open_template()["params"])
    assert shown["content"] == variant_of(session, task, shown["variant"])["content"]


def test_variant_answer_is_scored_against_the_variant_key(client, account, session):
    task = with_template(session)
    add_review(session, account, task)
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
    add_review(session, account, task)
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


def open_with_template(session):
    original = open_task()
    task = make_task(
        session,
        number=2,
        content=original.content,
        answer_format="otwarte",
        choices=None,
        answer=original.answer,
        scoring=original.scoring,
        solutions=[{"name": "I sposób", "content": "$2x = 3$, więc $x = 1{,}5$."}],
        review_status="sprawdzone",
    )
    entries = [{"task": task.id, "template": open_template()}]
    import_templates(session, {"read_method": "recznie", "templates": entries})
    session.get(TaskTemplate, task.id).review_status = "sprawdzone"
    session.flush()
    return task


def graded_with(monkeypatch):
    seen = {}

    def fake_grade(content, scoring, answer, max_points, **details):
        seen.update(content=content, scoring=scoring, answer=answer, solutions=details["solutions"])
        return Grade(
            points=1, explanation="", reading="", model="model", reply=model_reply('{"points": 1}')
        )

    monkeypatch.setattr(practice, "grade", fake_grade)
    return seen


def test_photo_of_a_variant_is_graded_with_the_variant_numbers(
    client, account, session, monkeypatch
):
    task = open_with_template(session)
    seen = graded_with(monkeypatch)

    response = client.post(
        f"/api/practice/tasks/{task.id}/grade",
        json={"mode": "cwiczenie", "text": "x = 3/4", "variant": {"a": 4, "b": 3}},
        headers=COOKIE,
    )

    assert response.status_code == 200
    assert seen["content"] == "Rozwiąż równanie $4x = 3$."
    assert seen["answer"] == "$x=\\frac{3}{4}$"
    assert "2 pkt za $x=0{,}75$" in seen["scoring"]
    # Rozwiązania CKE zostają, ale z ostrzeżeniem i treścią oryginału, do którego są.
    assert "nieaktualne" in seen["solutions"]
    assert "Rozwiąż równanie $2x = 3$." in seen["solutions"]
    assert "$x = 1{,}5$" in seen["solutions"]
    assert session.scalar(select(Solution.variant)) == {"a": 4, "b": 3}


def test_saved_solution_is_graded_with_its_own_variant(client, account, session, monkeypatch):
    task = open_with_template(session)
    solution = Solution(
        account_id=account.id,
        task_id=task.id,
        mode="cwiczenie",
        points=0,
        open_answer={"answers": ["1"]},
        variant={"a": 5, "b": 2},
    )
    session.add(solution)
    session.flush()
    seen = graded_with(monkeypatch)

    client.post(
        f"/api/practice/tasks/{task.id}/grade",
        json={"mode": "cwiczenie", "text": "x = 2/5", "solution_id": solution.id, "variant": None},
        headers=COOKIE,
    )

    assert seen["content"] == "Rozwiąż równanie $5x = 2$."


def test_original_gets_the_cke_solutions_without_a_warning(client, account, session, monkeypatch):
    task = open_with_template(session)
    seen = graded_with(monkeypatch)

    client.post(
        f"/api/practice/tasks/{task.id}/grade",
        json={"mode": "cwiczenie", "text": "x = 1,5"},
        headers=COOKIE,
    )

    assert seen["content"] == "Rozwiąż równanie $2x = 3$."
    assert "nieaktualne" not in seen["solutions"]
    assert "$x = 1{,}5$" in seen["solutions"]


def test_tutor_text_of_a_variant_warns_about_numbers_of_the_cke_solutions(session):
    task = open_with_template(session)
    shown = practice.shown_task(session, task, {"a": 4, "b": 3})

    described = practice.task_for_model(shown, task)

    assert "Rozwiąż równanie $4x = 3$." in described
    assert "nieaktualne" in described
    assert "nieaktualne" not in practice.task_for_model(task)


def test_wrong_version_is_not_repeated_while_others_wait(client, account, session):
    task = with_template(session)
    add_review(session, account, task)
    first = next_review(client)["task"]["variant"]

    solve(client, task.id, answer="A", variant=first, mode="powtorka")

    assert next_review(client)["task"]["variant"] not in (None, first)


def topic_progress(client, topic):
    response = client.get("/api/practice/progress/matura-podstawowa", headers=COOKIE)
    return response.json()["topics"][topic]


def test_variant_alone_does_not_cross_the_task_off(client, account, session):
    task = with_template(session)
    topic = session.get(Topic, task.topic_id).code
    solve(client, task.id, answer="A", variant={"a": 3, "b": 2, "c": 4})
    after_variant = topic_progress(client, topic)
    waiting = client.get(
        f"/api/practice/topic/matura-podstawowa/{topic}/next", headers=COOKIE
    ).json()

    solve(client, task.id, answer="A")

    assert (after_variant["done"], after_variant["recent"]["attempts"]) == (0, 1)
    assert (waiting["left"], waiting["task"]["variant"]) == (1, None)
    assert topic_progress(client, topic)["done"] == 1
