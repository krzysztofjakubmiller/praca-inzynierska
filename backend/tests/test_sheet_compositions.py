from datetime import UTC, datetime

from app.models import SheetComposition, SourceKind, TaskTemplate
from app.sheet_catalog import DECEMBER_2026, MAY_2026
from tests.test_practice import COOKIE, account, client  # noqa: F401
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
    assert shown == lesson["sheet"]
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
