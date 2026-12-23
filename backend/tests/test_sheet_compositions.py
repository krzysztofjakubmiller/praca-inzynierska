from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app import practice
from app.grading import Grade, UnreadableSolution
from app.models import (
    Account,
    SheetAttempt,
    SheetComposition,
    SheetVariant,
    Solution,
    SourceKind,
    TaskTemplate,
)
from app.sheet_catalog import DECEMBER_2026, MAY_2026
from app.variants import variant_of
from tests.test_practice import COOKIE, account, client, model_reply  # noqa: F401
from tests.test_task import make_task, row_id
from tests.test_variants import POWERS, powers_template

PANEL = {"Authorization": "Bearer haslo-panelu"}
COMPOSITIONS = "/api/panel/sheet-compositions"
SHEETS = "/api/sheets/matura-podstawowa"


def sources(session, december_ready):
    may = make_task(
        session, year=2026, number=1, review_status="sprawdzone", **POWERS,
    )
    december = make_task(
        session,
        year=2026,
        month=12,
        number=1,
        source_kind_id=row_id(session, SourceKind, "matura-podstawowa", "probny"),
        review_status="sprawdzone" if december_ready else "do-sprawdzenia",
        answer="C" if december_ready else None,
    )
    session.add(TaskTemplate(
        task_id=may.id, body=powers_template(), review_status="sprawdzone",
        read_method="recznie", check_result={},
    ))
    if december_ready:
        session.add(TaskTemplate(
            task_id=december.id, body={}, review_status="bez-wariantu",
            read_method="recznie", check_result={},
        ))
    session.flush()
    return may, december


def selection(may, december):
    return {
        "exam": "matura-podstawowa", "title": "Maj i grudzień",
        "sources": [MAY_2026, DECEMBER_2026], "task_ids": [may.id, december.id],
        "seed": 1, "shuffle": True,
    }


def test_catalog_draft_and_draw_report_missing_data(client, session, account):
    may, december = sources(session, december_ready=False)
    catalogs = [
        client.get(f"{COMPOSITIONS}/sources/{exam}", headers=PANEL).json()
        for exam in ("e8", "matura-podstawowa", "matura-rozszerzona")
    ]
    assert [len(entries) for entries in catalogs] == [3, 3, 2]
    assert catalogs[0][1]["problems"] == ["Brak zadań w bazie"]
    assert "Brak klucza odpowiedzi" in catalogs[1][1]["tasks"][0]["problems"]
    body = selection(may, december)
    draw = {field: body[field] for field in ("exam", "sources", "seed")} | {"points": 2}
    draws = [client.post(f"{COMPOSITIONS}/draw", json=draw, headers=PANEL) for _ in range(2)]
    assert all(result.status_code == 200 for result in draws)
    assert draws[0].json() == draws[1].json()
    assert set(draws[0].json()["task_ids"]) == {may.id, december.id}

    saved = client.post(COMPOSITIONS, json=body, headers=PANEL)
    assert saved.status_code == 201
    draft = saved.json()
    assert not draft["frozen"]
    path = f'{COMPOSITIONS}/{draft["id"]}/preview'
    assert client.get(path + "/dom", headers=COOKIE).status_code == 401
    preview = client.get(path + "/dom", headers=PANEL).json()
    assert preview["answers"] == [{"task_id": may.id, "key": may.answer}]
    assert [task["id"] for task in preview["sheet"]["tasks"]] == [may.id, december.id]
    assert all(not {"answer", "scoring", "key"} & task.keys() for task in preview["sheet"]["tasks"])
    assert client.get(path + "/lekcja", headers=PANEL).status_code == 422
    assert any("Brak klucza" in problem for problem in draft["problems"])
    assert client.post(f'{COMPOSITIONS}/{draft["id"]}/approve', headers=PANEL).status_code == 422
    assert client.get(f"{SHEETS}/sprawdzajace", headers=COOKIE).json() == []


def test_saved_editions_keep_rendered_tasks_and_keys_after_template_change(client, session, account):
    may, december = sources(session, december_ready=True)
    body = selection(may, december)
    saved = client.post(COMPOSITIONS, json=body, headers=PANEL).json()
    assert saved["frozen"] and not saved["approved"]
    base = f'{COMPOSITIONS}/{saved["id"]}'
    key = f'zestaw-{saved["id"]}-lekcja'
    assert client.get(f"{SHEETS}/{key}", headers=COOKIE).status_code == 404
    assert client.get(f"{base}/preview/lekcja", headers=COOKIE).status_code == 401
    home = client.get(f"{base}/preview/dom", headers=PANEL).json()
    assert [row["key"] for row in home["answers"]] == [may.answer, december.answer]
    lesson = client.get(f"{base}/preview/lekcja", headers=PANEL).json()
    assert [task["id"] for task in home["sheet"]["tasks"]] == [may.id, december.id]
    assert [task["id"] for task in lesson["sheet"]["tasks"]] == [december.id, may.id]
    assert home["sheet"]["tasks"][0]["content"] != lesson["sheet"]["tasks"][1]["content"]
    assert home["sheet"]["tasks"][0]["variant"] is None
    assert lesson["sheet"]["tasks"][1]["variant"]

    original = may.content
    may.content = "Poprawiona treść"
    session.flush()
    assert client.post(f"{base}/approve", headers=PANEL).status_code == 409
    may.content = original
    session.flush()
    assert client.post(f"{base}/approve", headers=PANEL).status_code == 200
    session.delete(session.get(TaskTemplate, may.id))
    may.answer = "D"
    session.flush()

    shown = client.get(f"{SHEETS}/{key}", headers=COOKIE).json()
    assert shown == lesson["sheet"] | {"variant_number": None, "variant_name": None}
    assert all("key" not in task and "answer" not in task for task in shown["tasks"])
    answers = {item["task_id"]: item["key"] for item in lesson["answers"]}
    submitted = client.post(
        f"{SHEETS}/{key}", headers=COOKIE,
        json={
            "started_at": datetime.now(UTC).isoformat(),
            "paused_seconds": 0,
            "answers": [{"task_id": may.id, "answer": answers[may.id], "seconds": 1}],
        },
    )
    assert submitted.status_code == 200
    result = client.get(f'/api/sheets/attempts/{submitted.json()["id"]}', headers=COOKIE).json()
    assert result["points"] == 1
    assert result["key"] == key
    assert [(task["task_id"], task["key"], task["number"]) for task in result["tasks"]] == [
        (december.id, answers[december.id], 1), (may.id, answers[may.id], 2),
    ]
    listed = client.get(f"{SHEETS}/sprawdzajace", headers=COOKIE).json()
    assert listed[1]["last"]["points"] == 1


def test_print_by_exam_number_after_import(client, session, account):
    entry = SheetComposition(
        exam="matura-podstawowa", title="Maj i grudzień",
        selection={
            "exam": "matura-podstawowa", "title": "Maj i grudzień", "seed": 1,
            "sources": [MAY_2026, DECEMBER_2026], "points_per_source": 1,
            "references": [[DECEMBER_2026, "1"], [MAY_2026, "1"]],
        },
    )
    session.add(entry)
    session.flush()
    path = f"{COMPOSITIONS}/{entry.id}"
    assert client.get(path + "/preview/dom", headers=PANEL).status_code == 422
    may, december = sources(session, december_ready=False)
    detail = client.get(path, headers=PANEL).json()
    assert detail["selection"]["task_ids"] == [december.id, may.id]
    data = client.get(path + "/preview/dom", headers=PANEL).json()
    assert [task["id"] for task in data["sheet"]["tasks"]] == [december.id, may.id]
    assert data["answers"] == [{"task_id": may.id, "key": may.answer}]
    december.max_points = 2
    session.flush()
    assert client.get(path + "/preview/dom", headers=PANEL).status_code == 422


def test_original_only_composition_needs_no_templates(client, session, account):
    may, december = sources(session, december_ready=True)
    for task in (may, december):
        session.delete(session.get(TaskTemplate, task.id))
    session.flush()
    body = selection(may, december) | {"lesson": False}
    saved = client.post(COMPOSITIONS, json=body, headers=PANEL).json()
    assert (saved["editions"], saved["problems"]) == (["dom"], [])
    base = f'{COMPOSITIONS}/{saved["id"]}'
    assert client.post(f"{base}/approve", headers=PANEL).status_code == 200
    assert client.get(f"{base}/preview/lekcja", headers=PANEL).status_code == 422

    listed = client.get(f"{SHEETS}/sprawdzajace", headers=COOKIE).json()
    key = f'zestaw-{saved["id"]}-dom'
    assert [(sheet["key"], sheet["title"]) for sheet in listed] == [(key, "Maj i grudzień")]
    assert client.get(f'{SHEETS}/zestaw-{saved["id"]}-lekcja', headers=COOKIE).status_code == 404

    tasks = client.get(f"{SHEETS}/{key}", headers=COOKIE).json()["tasks"]
    assert [task["id"] for task in tasks] == [may.id, december.id]


# Zadanie z maja ma szablon, zadanie z grudnia zostaje w wariancie takie jak w zestawie.
def test_variant_of_a_composition_has_its_own_numbers_and_result(client, session, account):
    may, december = sources(session, december_ready=True)
    body = selection(may, december) | {"lesson": False}
    saved = client.post(COMPOSITIONS, json=body, headers=PANEL).json()
    client.post(f'{COMPOSITIONS}/{saved["id"]}/approve', headers=PANEL)
    base = f'zestaw-{saved["id"]}-dom'

    created = client.post(f"{SHEETS}/{base}/warianty", headers=COOKIE)
    key = created.json()["key"]
    params = session.scalar(select(SheetVariant)).params
    changed = variant_of(session, may, params[str(may.id)])
    shown = client.get(f"{SHEETS}/{key}", headers=COOKIE).json()

    assert list(params) == [str(may.id)]
    assert (shown["key"], shown["title"], shown["variant_number"]) == (key, "Maj i grudzień", 1)
    assert [task["number"] for task in shown["tasks"]] == [1, 2]
    assert [task["content"] for task in shown["tasks"]] == [changed["content"], december.content]
    assert shown["tasks"][0]["variant"] == params[str(may.id)]

    attempt = client.post(
        f"{SHEETS}/{key}", headers=COOKIE,
        json={
            "started_at": datetime.now(UTC).isoformat(),
            "paused_seconds": 0,
            "answers": [{"task_id": may.id, "answer": changed["answer"], "seconds": 1}],
        },
    ).json()["id"]
    result = client.get(f"/api/sheets/attempts/{attempt}", headers=COOKIE).json()
    listed = client.get(f"{SHEETS}/sprawdzajace", headers=COOKIE).json()
    solved = client.get(f"{SHEETS}/rozwiazane", headers=COOKIE).json()

    assert (result["key"], result["title"], result["variant_number"]) == (key, "Maj i grudzień", 1)
    assert (result["points"], result["tasks"][0]["key"]) == (1, changed["answer"])
    assert result["tasks"][0]["content"] == changed["content"]
    assert [(row["key"], row["variant_of"], row["variant_tasks"], row["last"]) for row in listed] == [
        (base, None, 1, None),
        (key, base, 1, {"id": attempt, "points": 1}),
    ]
    assert [(row["title"], row["variant_number"]) for row in solved] == [("Maj i grudzień", 1)]

    assert client.delete(f"{SHEETS}/{key}", headers=COOKIE).status_code == 204
    after = client.get(f"/api/sheets/attempts/{attempt}", headers=COOKIE).json()
    assert after == {**result, "variant_number": 0}


# Zatwierdzony arkusz z oryginałów: zamknięte z maja i otwarte z grudnia.
@pytest.fixture
def checkable(client, session, account):
    may, december = sources(session, december_ready=True)
    for task in (may, december):
        session.delete(session.get(TaskTemplate, task.id))
    december.answer_format = "otwarte"
    december.choices = None
    december.answer = "$x = 3$"
    december.scoring = {"results": [{"expected": "$x = 3$", "kind": "liczba"}], "rules": "1 pkt"}
    session.flush()
    body = selection(may, december) | {"lesson": False}
    saved = client.post(COMPOSITIONS, json=body, headers=PANEL).json()
    client.post(f'{COMPOSITIONS}/{saved["id"]}/approve', headers=PANEL)
    return may, december, f'{SHEETS}/zestaw-{saved["id"]}-dom'


STARTED = {"started_at": "2026-12-19T10:00:00Z"}


def check(client, path, attempt_id=None, started=STARTED, **answer):
    body = {**started, "attempt_id": attempt_id, "answer": {"seconds": 5, **answer}}
    return client.post(f"{path}/sprawdz", json=body, headers=COOKIE)


def save(client, path, attempt_id=None, *answers):
    body = {**STARTED, "attempt_id": attempt_id, "paused_seconds": 0, "answers": answers}
    return client.put(f"{path}/odpowiedzi", json=body, headers=COOKIE)


def test_checked_answer_is_final(client, session, checkable):
    may, _, path = checkable

    first = check(client, path, task_id=may.id, answer="D").json()
    again = check(client, path, first["attempt_id"], task_id=may.id, answer=may.answer).json()

    assert (first["points"], first["answer"]) == (0, may.answer)
    assert again == first
    body = {
        **STARTED, "attempt_id": first["attempt_id"], "paused_seconds": 0,
        "answers": [{"task_id": may.id, "answer": may.answer, "seconds": 40}],
    }
    handed_in = client.post(path, json=body, headers=COOKIE).json()
    assert handed_in["id"] == first["attempt_id"]
    result = client.get(f'/api/sheets/attempts/{handed_in["id"]}', headers=COOKIE).json()
    assert result["points"] == 0
    assert [(task["answer"], task["seconds"]) for task in result["tasks"]] == [("D", 40), (None, 0)]


def test_started_attempt_is_hidden_until_handed_in(client, checkable):
    may, december, path = checkable
    attempt_id = check(client, path, task_id=may.id, answer=may.answer).json()["attempt_id"]

    assert client.get(f"/api/sheets/attempts/{attempt_id}", headers=COOKIE).status_code == 404
    assert client.get("/api/panel/sheets", headers=PANEL).json() == []
    assert client.get(f"{SHEETS}/sprawdzajace", headers=COOKIE).json()[0]["last"] is None

    body = {**STARTED, "attempt_id": attempt_id, "paused_seconds": 0, "answers": []}
    assert client.post(path, json=body, headers=COOKIE).json() == {"id": attempt_id}
    assert client.post(path, json=body, headers=COOKIE).json() == {"id": attempt_id}
    assert client.get(f"{SHEETS}/sprawdzajace", headers=COOKIE).json()[0]["last"]["points"] == 1
    late = check(client, path, attempt_id, task_id=december.id, answers=["3"])
    assert late.status_code == 409


def test_tutor_points_from_before_handing_in_stay_in_the_result(client, checkable, monkeypatch):
    _, december, path = checkable
    checked = check(client, path, task_id=december.id, answers=["4"]).json()
    assert checked["points"] == 0
    monkeypatch.setattr(practice, "grade", lambda *args, **details: Grade(
        points=1, explanation="Dobra metoda.", reading="x = 4", model="model", reply=model_reply("{}"),
    ))

    graded = client.post(
        f"/api/practice/tasks/{december.id}/grade", headers=COOKIE,
        json={"mode": "arkusz", "solution_id": checked["id"], "image": "aGVq"},
    )

    assert graded.json()["points"] == 1
    body = {
        **STARTED, "attempt_id": checked["attempt_id"], "paused_seconds": 0,
        "answers": [{"task_id": december.id, "answers": ["4"], "seconds": 60}],
    }
    client.post(path, json=body, headers=COOKIE)
    result = client.get(f'/api/sheets/attempts/{checked["attempt_id"]}', headers=COOKIE).json()
    assert (result["points"], result["tasks"][1]["tutor_graded"]) == (1, True)


def test_unfinished_sheet_comes_back_from_the_server(client, session, checkable, monkeypatch):
    may, december, path = checkable
    assert client.get(f"{path}/rozpoczete", headers=COOKIE).json() is None
    attempt_id = check(client, path, task_id=may.id, answer="D").json()["attempt_id"]
    proof = check(client, path, attempt_id, task_id=december.id, answers=["4"]).json()
    grades = iter([1, 0])
    monkeypatch.setattr(practice, "grade", lambda *args, **details: (
        lambda points: Grade(
            points=points, explanation=f"Ocena na {points}.", reading="x = 4", model="model",
            reply=model_reply(
                f'{{"readable": true, "points": {points},'
                f' "explanation": "Ocena na {points}.", "reading": "x = 4"}}'
            ),
        )
    )(next(grades)))
    for _ in range(2):
        client.post(
            f"/api/practice/tasks/{december.id}/grade", headers=COOKIE,
            json={"mode": "arkusz", "solution_id": proof["id"], "image": "aGVq"},
        )

    saved = client.get(f"{path}/rozpoczete", headers=COOKIE).json()

    assert saved["attempt_id"] == attempt_id
    closed, opened = saved["solutions"]
    assert (closed["task_id"], closed["answer"], closed["seconds"]) == (may.id, "D", 5)
    assert closed["checked"]["answer"] == may.answer
    assert opened["answers"] == ["4"]
    # Druga, słabsza ocena nie zmieniła punktów, więc wraca wyjaśnienie pierwszej.
    assert (opened["checked"]["points"], opened["checked"]["explanation"]) == (1, "Ocena na 1.")


def test_marked_answers_are_kept_without_showing_the_result(client, session, checkable):
    may, december, path = checkable
    marked = {"task_id": may.id, "answer": may.answer, "seconds": 30}
    empty = {"task_id": december.id, "answers": [""], "seconds": 10}
    reply = save(client, path, None, marked, empty).json()
    attempt_id = reply["attempt_id"]
    assert reply == {"attempt_id": attempt_id}
    assert session.scalar(select(Solution)) is None
    # Numer podejścia nie doszedł do przeglądarki, więc następny zapis znów go nie ma.
    assert save(client, path, None, marked, empty).json()["attempt_id"] == attempt_id

    saved = client.get(f"{path}/rozpoczete", headers=COOKIE).json()
    assert saved["attempt_id"] == attempt_id
    rows = {row["task_id"]: (row["seconds"], row["checked"]) for row in saved["solutions"]}
    assert rows == {may.id: (30, None), december.id: (10, None)}

    # Sprawdzona odpowiedź zastępuje zapisaną, a oddanie liczy ostateczne odpowiedzi.
    check(client, path, attempt_id, task_id=may.id, answer="D")
    save(client, path, attempt_id, marked, empty | {"answers": ["3"]})
    rows = client.get(f"{path}/rozpoczete", headers=COOKIE).json()["solutions"]
    assert [(row["task_id"], bool(row["checked"])) for row in rows] == [
        (may.id, True), (december.id, False),
    ]
    body = {
        **STARTED, "attempt_id": attempt_id, "paused_seconds": 0,
        "answers": [marked, empty | {"answers": ["3"]}],
    }
    assert client.post(path, json=body, headers=COOKIE).json()["id"] == attempt_id
    result = client.get(f"/api/sheets/attempts/{attempt_id}", headers=COOKIE).json()
    assert result["points"] == december.max_points
    kept = select(SheetAttempt.id).where(SheetAttempt.draft.is_not(None))
    assert session.scalar(kept) is None
    assert save(client, path, attempt_id, marked).status_code == 409


def test_only_the_latest_unfinished_attempt_of_the_student_comes_back(client, session, checkable):
    may, _, path = checkable
    first = check(client, path, task_id=may.id, answer="D").json()["attempt_id"]
    later = {"started_at": "2026-12-19T12:00:00Z"}
    latest = check(client, path, started=later, task_id=may.id, answer="D").json()["attempt_id"]
    assert latest != first
    assert client.get(f"{path}/rozpoczete", headers=COOKIE).json()["attempt_id"] == latest

    body = {**STARTED, "attempt_id": latest, "paused_seconds": 0, "answers": []}
    assert client.post(path, json=body, headers=COOKIE).status_code == 200
    assert client.get(f"{path}/rozpoczete", headers=COOKIE).json() is None

    other = Account(email="ktos@example.com", password_hash="skrot")
    session.add(other)
    session.flush()
    session.get(SheetAttempt, latest).account_id = other.id
    session.get(SheetAttempt, first).account_id = other.id
    session.flush()
    assert client.get(f"{path}/rozpoczete", headers=COOKIE).json() is None


def test_sheet_answer_written_in_the_chat_waits_for_the_grade(
    client, session, checkable, monkeypatch
):
    _, december, path = checkable
    said = [{"role": "user", "content": "x = 3"}]
    body = {**STARTED, "messages": said, "answer": {"task_id": december.id, "seconds": 40}}
    reply = '{"readable": true, "points": 1, "explanation": "Dobrze.", "reading": "x = 3"}'
    questions = iter(["Skąd to 3?", ""])
    monkeypatch.setattr(practice, "grade_conversation", lambda *args, **details: Grade(
        1, "Dobrze.", "x = 3", "model", model_reply(reply), next(questions),
    ))

    asked = client.post(f"{path}/sprawdz", json=body, headers=COOKIE).json()
    assert asked == {"question": "Skąd to 3?"}
    assert session.scalar(select(SheetAttempt)) is None

    sent = client.post(f"{path}/sprawdz", json=body, headers=COOKIE).json()
    assert (sent["points"], sent["chat"], sent["can_reread"]) == (1, True, False)
    assert sent["explanation"] == "Dobrze."


def test_photo_instead_of_a_typed_answer_is_graded_at_once(
    client, session, checkable, monkeypatch
):
    may, december, path = checkable
    body = {
        **STARTED, "image": "aGVq", "image_type": "image/jpeg",
        "answer": {"task_id": december.id, "answers": [""], "seconds": 70},
    }

    def unreadable(*args, **details):
        raise UnreadableSolution(model_reply("{}"))

    monkeypatch.setattr(practice, "grade", unreadable)
    assert client.post(f"{path}/sprawdz", json=body, headers=COOKIE).status_code == 422
    assert session.scalar(select(SheetAttempt)) is None

    reply = '{"readable": true, "points": 1, "explanation": "Dobrze.}", "reading": "x = 3"}'
    monkeypatch.setattr(practice, "grade", lambda *args, **details: Grade(
        points=1, explanation="Dobrze.", reading="x = 3", model="model", reply=model_reply(reply),
    ))
    sent = client.post(f"{path}/sprawdz", json=body, headers=COOKIE).json()

    assert (sent["points"], sent["photo"], sent["explanation"]) == (1, True, "Dobrze.")
    assert sent["can_reread"]
    closed = client.post(
        f"{path}/sprawdz", headers=COOKIE,
        json=body | {"attempt_id": sent["attempt_id"], "answer": {"task_id": may.id, "seconds": 1}},
    )
    assert closed.status_code == 422
    handed_in = {**STARTED, "attempt_id": sent["attempt_id"], "paused_seconds": 0, "answers": []}
    client.post(path, json=handed_in, headers=COOKIE)
    result = client.get(f'/api/sheets/attempts/{sent["attempt_id"]}', headers=COOKIE).json()
    task = result["tasks"][1]
    assert (task["points"], task["photo"], task["seconds"]) == (1, True, 70)


def test_started_attempt_of_someone_else_is_hidden(client, session, checkable):
    may, _, path = checkable
    attempt_id = check(client, path, task_id=may.id, answer="D").json()["attempt_id"]
    other = Account(email="ktos@example.com", password_hash="skrot")
    session.add(other)
    session.flush()
    session.get(SheetAttempt, attempt_id).account_id = other.id
    session.flush()

    assert check(client, path, attempt_id, task_id=may.id, answer="A").status_code == 404
