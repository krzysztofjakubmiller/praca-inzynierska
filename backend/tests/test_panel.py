import json

from sqlalchemy import select

from app.models import Task

EDITABLE = [
    "topic",
    "source",
    "year",
    "month",
    "number",
    "subnumber",
    "max_points",
    "content",
    "has_figure",
    "answer_format",
    "choices",
    "connector",
    "figures",
    "answer",
    "scoring",
    "solutions",
    "specific_difficulties",
    "dyscalculia",
    "review_status",
]


def import_tasks(client, *numbers):
    data = {
        "exam": "matura-podstawowa",
        "topic": "logarytmy",
        "read_method": "gemini",
        "read_model": "gemini-2.5-pro",
        "tasks": [
            {
                "source": "maj",
                "year": 2024,
                "month": 5,
                "number": number,
                "max_points": 1,
                "content": f"Zadanie {number}: oblicz $\\log_2 8$",
                "answer_format": "otwarte",
                "answer": "$3$",
            }
            for number in numbers
        ],
    }
    response = client.post("/api/panel/import", json={"text": json.dumps(data)})
    assert response.status_code == 200
    return response.json()["ids"]


def edit(client, task_id, **changes):
    task = client.get(f"/api/panel/tasks/{task_id}").json()
    body = {key: task[key] for key in EDITABLE} | changes
    return client.put(f"/api/panel/tasks/{task_id}", json=body)


def test_options_list_topics_and_sources_of_each_exam(client):
    exams = {exam["code"]: exam for exam in client.get("/api/panel/options").json()}

    assert len(exams["matura-podstawowa"]["topics"]) == 22
    assert len(exams["matura-rozszerzona"]["topics"]) == 17
    assert [source["name"] for source in exams["matura-podstawowa"]["sources"]] == [
        "Maj",
        "Czerwiec",
        "Sierpień",
        "Próbny",
    ]
    assert len(exams["e8"]["topics"]) == 20


def test_options_count_tasks_of_each_topic(client):
    import_tasks(client, 1, 2)

    exams = {exam["code"]: exam for exam in client.get("/api/panel/options").json()}
    counts = {topic["code"]: topic["tasks"] for topic in exams["matura-podstawowa"]["topics"]}

    assert counts["logarytmy"] == 2
    assert counts["algebra"] == 0


def test_imported_tasks_are_listed_for_review(client):
    ids = import_tasks(client, 1, 2)

    listed = client.get("/api/panel/tasks", params={"status": "do-sprawdzenia"}).json()

    assert [task["id"] for task in listed] == ids
    assert listed[0]["topic"] == "Logarytmy"
    assert listed[0]["source"] == "Maj"
    assert listed[0]["formula"] == 2023


def test_tasks_are_filtered_by_figure(client, session):
    with_figure, without_figure = import_tasks(client, 1, 2)
    task = session.get(Task, with_figure)
    task.has_figure = True
    task.figures = {"content": {"type": "nieznany"}}
    session.flush()

    def listed(has_figure):
        tasks = client.get("/api/panel/tasks", params={"has_figure": has_figure}).json()
        return [task["id"] for task in tasks]

    assert listed("true") == [with_figure]
    assert listed("false") == [without_figure]


SCORING = {"results": [{"expected": "$3$", "kind": "liczba"}], "rules": "1 pkt – $3$."}
SECTIONS = {
    "solutions": [{"name": "Sposób I", "content": "Liczymy $3$."}],
    "specific_difficulties": "Zapis $3=x$ też jest dobry.",
    "dyscalculia": {"rules": "1 pkt – poprawna metoda."},
}


def import_scoring(client, *numbers):
    data = {
        "exam": "matura-podstawowa",
        "source": "maj",
        "year": 2024,
        "month": 5,
        "tasks": [{"number": number, "max_points": 1, "scoring": SCORING} for number in numbers],
    }
    return client.post("/api/panel/import-scoring", json={"text": json.dumps(data)})


def test_scoring_is_added_by_source_without_changing_status(client, session):
    [task_id] = import_tasks(client, 1)
    edit(client, task_id, review_status="sprawdzone")

    response = import_scoring(client, 1)

    assert response.json() == {"ids": [task_id], "skipped": []}
    task = session.get(Task, task_id)
    assert task.scoring == SCORING
    assert task.review_status == "sprawdzone"


def test_scoring_import_problems_are_returned(client):
    response = client.post("/api/panel/import-scoring", json={"text": "{"})

    assert response.status_code == 422
    assert "niepoprawny JSON" in response.json()["detail"][0]


def test_tasks_missing_from_the_database_are_skipped(client):
    [task_id] = import_tasks(client, 1)

    response = import_scoring(client, 1, 7)

    assert response.status_code == 200
    assert response.json() == {"ids": [task_id], "skipped": ["7"]}


def test_open_tasks_without_scoring_are_listed(client):
    with_scoring, without_scoring = import_tasks(client, 1, 2)
    import_scoring(client, 1)

    listed = client.get("/api/panel/tasks", params={"without_scoring": "true"}).json()

    assert [task["id"] for task in listed] == [without_scoring]


def test_edit_saves_scoring(client):
    [task_id] = import_tasks(client, 1)

    edit(client, task_id, scoring=SCORING)

    assert client.get(f"/api/panel/tasks/{task_id}").json()["scoring"] == SCORING


def test_edit_keeps_all_cke_sections(client):
    [task_id] = import_tasks(client, 1)

    edit(client, task_id, scoring=SCORING, **SECTIONS)
    edit(client, task_id, content="Nowa treść $x$")

    task = client.get(f"/api/panel/tasks/{task_id}").json()
    assert {key: task[key] for key in SECTIONS} == SECTIONS


def test_exported_task_keeps_cke_sections(client):
    [task_id] = import_tasks(client, 1)
    edit(client, task_id, scoring=SCORING, **SECTIONS)

    [task] = client.post("/api/panel/export", json={"ids": [task_id]}).json()["tasks"]

    assert {key: task[key] for key in SECTIONS} == SECTIONS


def test_import_problems_are_returned(client):
    response = client.post("/api/panel/import", json={"text": "{"})

    assert response.status_code == 422
    assert response.json()["detail"][0].startswith("niepoprawny JSON")


def test_task_details_use_codes(client):
    [task_id] = import_tasks(client, 1)

    task = client.get(f"/api/panel/tasks/{task_id}").json()

    assert (task["exam"], task["topic"], task["source"]) == ("matura-podstawowa", "logarytmy", "maj")
    assert task["ai_content"] == task["content"]


def test_marking_as_reviewed_sets_the_date(client, session):
    [task_id] = import_tasks(client, 1)

    response = edit(client, task_id, content="Poprawiona treść", review_status="sprawdzone")

    assert response.status_code == 200
    assert response.json()["review_status"] == "sprawdzone"
    task = session.get(Task, task_id)
    assert task.content == "Poprawiona treść"
    assert task.ai_content != task.content
    assert task.reviewed_at is not None

    edit(client, task_id, review_status="do-sprawdzenia")
    session.refresh(task)
    assert task.reviewed_at is None


def test_edit_uses_import_rules(client):
    [task_id] = import_tasks(client, 1)

    response = edit(client, task_id, content="Oblicz $x", answer=None, review_status="sprawdzone")

    assert response.status_code == 422
    assert response.json()["detail"] == [
        "nieparzysta liczba znaków $",
        "sprawdzone zadanie musi mieć odpowiedź",
    ]


def test_edit_saves_figures(client):
    [task_id] = import_tasks(client, 1)
    figures = {"content": {"type": "os-liczbowa", "labels": [0, 1]}}

    response = edit(client, task_id, has_figure=True, figures=figures)

    assert response.status_code == 200
    assert response.json()["figures"] == figures


def test_edit_saves_connector(client):
    [task_id] = import_tasks(client, 1)
    choices = {"A": "są prostopadłe", "B": "nie są prostopadłe", "1": "$(6, 4)$", "2": "$(-6, 4)$"}

    response = edit(
        client,
        task_id,
        answer_format="dobieranie",
        choices=choices,
        connector="i przecinają się w punkcie $P$ o współrzędnych",
        answer="A1",
    )

    assert response.status_code == 200
    assert response.json()["connector"] == "i przecinają się w punkcie $P$ o współrzędnych"


def test_edit_cannot_create_duplicate(client):
    first, second = import_tasks(client, 1, 2)

    response = edit(client, second, number=1)

    assert response.status_code == 422
    assert "już jest w bazie" in response.json()["detail"][0]


def test_deleted_task_is_gone(client, session):
    [task_id] = import_tasks(client, 1)

    assert client.delete(f"/api/panel/tasks/{task_id}").status_code == 204
    assert client.get(f"/api/panel/tasks/{task_id}").status_code == 404
    assert session.scalar(select(Task.id)) is None


def test_topic_of_many_tasks_changes_at_once(client):
    first, second, third = import_tasks(client, 1, 2, 3)

    response = client.post(
        "/api/panel/tasks/topic", json={"ids": [first, third], "topic": "algebra"}
    )

    assert response.json() == {"changed": 2}
    topics = [
        client.get(f"/api/panel/tasks/{task_id}").json()["topic"]
        for task_id in (first, second, third)
    ]
    assert topics == ["algebra", "logarytmy", "algebra"]


def test_topic_change_rejects_unknown_topic_and_missing_task(client):
    [task_id] = import_tasks(client, 1)

    unknown = client.post(
        "/api/panel/tasks/topic", json={"ids": [task_id], "topic": "geometria-sferyczna"}
    )
    missing = client.post(
        "/api/panel/tasks/topic", json={"ids": [task_id, 999], "topic": "algebra"}
    )

    assert unknown.json()["detail"] == ["nieznany temat geometria-sferyczna"]
    assert missing.json()["detail"] == ["części zaznaczonych zadań nie ma w bazie"]
    assert client.get(f"/api/panel/tasks/{task_id}").json()["topic"] == "logarytmy"


def test_reviewed_tasks_go_back_to_review(client, session):
    first, second = import_tasks(client, 1, 2)
    edit(client, first, review_status="sprawdzone")
    edit(client, second, review_status="sprawdzone")

    response = client.post("/api/panel/tasks/reopen", json={"ids": [first, second]})

    assert response.json() == {"changed": 2}
    tasks = [session.get(Task, task_id) for task_id in (first, second)]
    assert [task.review_status for task in tasks] == ["do-sprawdzenia", "do-sprawdzenia"]
    assert [task.reviewed_at for task in tasks] == [None, None]


def test_next_task_skips_reviewed_and_wraps_around(client):
    first, second, third = import_tasks(client, 1, 2, 3)
    edit(client, first, review_status="sprawdzone")

    assert client.get("/api/panel/next", params={"after": first}).json() == {"id": second}
    assert client.get("/api/panel/next", params={"after": third}).json() == {"id": second}


def test_exported_tasks_can_be_imported_again(client):
    ids = import_tasks(client, 2, 1)

    exported = client.post("/api/panel/export", json={"ids": ids}).json()
    for task_id in ids:
        client.delete(f"/api/panel/tasks/{task_id}")
    response = client.post("/api/panel/import", json={"text": json.dumps(exported)})

    assert exported["topic"] == "logarytmy"
    assert [task["number"] for task in exported["tasks"]] == [2, 1]
    assert "subnumber" not in exported["tasks"][0]
    assert response.status_code == 200


def test_exported_tasks_keep_the_formula(client, session):
    ids = import_tasks(client, 1, 2)
    for task_id in ids:
        session.get(Task, task_id).formula = 2015
    session.flush()

    exported = client.post("/api/panel/export", json={"ids": ids}).json()
    for task_id in ids:
        client.delete(f"/api/panel/tasks/{task_id}")
    imported = client.post("/api/panel/import", json={"text": json.dumps(exported)}).json()["ids"]

    assert [session.get(Task, task_id).formula for task_id in imported] == [2015, 2015]


def test_export_needs_tasks_with_one_formula(client, session):
    first, second = import_tasks(client, 1, 2)
    session.get(Task, second).formula = 2015
    session.flush()

    assert client.post("/api/panel/export", json={"ids": [first, second]}).status_code == 422


def test_export_needs_tasks_from_one_topic(client):
    first, second = import_tasks(client, 1, 2)
    client.post("/api/panel/tasks/topic", json={"ids": [second], "topic": "algebra"})

    response = client.post("/api/panel/export", json={"ids": [first, second]})

    assert response.status_code == 422
    assert "z jednego tematu" in response.json()["detail"][0]


def test_figure_preview_adds_formula_points(client):
    graph = {"kind": "wzor", "formula": "2x", "from": 0, "to": 1}
    plane = {"type": "uklad-wspolrzednych", "x": [-1, 2], "y": [-1, 3], "graphs": [graph]}
    figures = {"content": plane}

    preview = client.post("/api/panel/figures", json=figures).json()

    [shown] = preview["figures"]["content"]["graphs"]
    assert shown["points"][0] == [0, 0]
    assert shown["points"][-1] == [1, 2]
    assert preview["problems"] == []


def test_figure_preview_returns_problems(client):
    wrong_type = {"content": {"type": "os-liczbowa", "labels": "0"}}
    empty_axis = {"content": {"type": "os-liczbowa", "labels": []}}

    assert client.post("/api/panel/figures", json=wrong_type).json()["figures"] is None
    preview = client.post("/api/panel/figures", json=empty_axis).json()
    assert preview["figures"] == empty_axis
    assert preview["problems"] == ["rysunek content: oś bez podpisów, kropek i końców przedziałów"]
