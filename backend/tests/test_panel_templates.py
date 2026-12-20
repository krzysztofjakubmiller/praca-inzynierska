from app.models import TaskTemplate
from app.panel import sheet_name
from tests.test_task import make_task
from tests.test_variants import POWERS, powers_template


def test_task_without_template_gives_null(client, session):
    task = make_task(session, **POWERS)

    response = client.get(f"/api/panel/tasks/{task.id}/template")

    assert response.status_code == 200
    assert response.json() is None


def test_template_requires_panel_password(client, session):
    task = make_task(session, **POWERS)
    client.headers["Authorization"] = "Bearer haslo-testowe"

    assert client.get(f"/api/panel/tasks/{task.id}/template").status_code == 401


def test_saved_template_is_checked_and_previewed(client, session):
    task = make_task(session, **POWERS)

    details = client.put(f"/api/panel/tasks/{task.id}/template", json={"body": powers_template()}).json()

    assert details["review_status"] == "do-sprawdzenia"
    assert details["read_method"] == "recznie"
    assert details["check_result"]["passed"] is True
    original, *variants = details["preview"]
    assert original["variant"] is None
    assert original["content"] == "Liczba $2^{3} \\cdot 2^{4}$ jest równa"
    assert original["answer"] == "A"
    assert 1 <= len(variants) <= 3
    assert all(set(variant["variant"]) == {"a", "b", "c"} for variant in variants)


def test_fix_in_panel_keeps_the_ai_copy(client, session):
    task = make_task(session, **POWERS)
    session.add(
        TaskTemplate(
            task_id=task.id,
            body={"od": "ai"},
            ai_body={"od": "ai"},
            read_method="gemini",
            read_model="gemini-2.5-pro",
            review_status="sprawdzone",
            check_result={"passed": False},
        )
    )
    session.flush()

    details = client.put(f"/api/panel/tasks/{task.id}/template", json={"body": powers_template()}).json()

    assert details["ai_body"] == {"od": "ai"}
    assert (details["read_method"], details["read_model"]) == ("gemini", "gemini-2.5-pro")
    assert details["review_status"] == "do-sprawdzenia"


def test_accept_marks_template_as_checked(client, session):
    task = make_task(session, **POWERS)
    client.put(f"/api/panel/tasks/{task.id}/template", json={"body": powers_template()})

    response = client.post(f"/api/panel/tasks/{task.id}/template/accept")

    assert response.status_code == 200
    assert response.json()["review_status"] == "sprawdzone"
    assert session.get(TaskTemplate, task.id).reviewed_at is not None


def test_accept_marks_open_comments_as_done(client, session):
    task = make_task(session, **POWERS)
    other = make_task(session, number=6, **POWERS)
    for item in (task, other):
        client.put(f"/api/panel/tasks/{item.id}/template", json={"body": powers_template()})
        client.post(
            f"/api/panel/tasks/{item.id}/template/comments",
            json={"whole_template": True, "text": "za mało wariantów"},
        )

    client.post(f"/api/panel/tasks/{task.id}/template/accept")
    comments = client.get(f"/api/panel/tasks/{task.id}/template").json()["comments"]
    other_comments = client.get(f"/api/panel/tasks/{other.id}/template").json()["comments"]

    assert [item["done"] for item in comments] == [True]
    assert [item["done"] for item in other_comments] == [False]

    client.post("/api/panel/templates/accept", json={"exam": "matura-podstawowa", "topic": "logarytmy"})
    other_comments = client.get(f"/api/panel/tasks/{other.id}/template").json()["comments"]

    assert [item["done"] for item in other_comments] == [True]


def test_failing_template_cannot_be_accepted(client, session):
    task = make_task(session, **POWERS)
    client.put(f"/api/panel/tasks/{task.id}/template", json={"body": powers_template(answer="B")})

    response = client.post(f"/api/panel/tasks/{task.id}/template/accept")

    assert response.status_code == 422
    assert response.json()["detail"] == ["klucz B zamiast A"]
    assert session.get(TaskTemplate, task.id).review_status == "do-sprawdzenia"


def test_template_can_be_deleted(client, session):
    task = make_task(session, **POWERS)
    client.put(f"/api/panel/tasks/{task.id}/template", json={"body": powers_template()})

    assert client.delete(f"/api/panel/tasks/{task.id}/template").status_code == 204
    assert session.get(TaskTemplate, task.id) is None
    assert client.delete(f"/api/panel/tasks/{task.id}/template").status_code == 404


def test_task_list_shows_and_filters_template_status(client, session):
    with_template = make_task(session, **POWERS)
    without_template = make_task(session, number=6)
    client.put(f"/api/panel/tasks/{with_template.id}/template", json={"body": powers_template()})

    def listed(template):
        tasks = client.get("/api/panel/tasks", params={"template": template}).json()
        return [(task["id"], task["template_status"]) for task in tasks]

    assert (with_template.id, "do-sprawdzenia") in listed("do-sprawdzenia")
    assert (without_template.id, None) in listed("brak")
    assert all(status is None for _, status in listed("brak"))
    assert not listed("sprawdzone")


def test_topic_preview_lists_templates_with_variants(client, session):
    task = make_task(session, **POWERS)
    make_task(session, number=6)
    client.put(f"/api/panel/tasks/{task.id}/template", json={"body": powers_template()})

    listed = client.get(
        "/api/panel/templates/preview", params={"exam": "matura-podstawowa", "topic": "logarytmy"}
    ).json()

    assert [item["task_id"] for item in listed] == [task.id]
    assert listed[0]["source"] == "Maj"
    assert listed[0]["preview"][0]["variant"] is None
    assert len(listed[0]["preview"]) > 1


def test_topic_accept_takes_only_passing_templates(client, session):
    good = make_task(session, **POWERS)
    bad = make_task(session, number=6, **POWERS)
    client.put(f"/api/panel/tasks/{good.id}/template", json={"body": powers_template()})
    client.put(f"/api/panel/tasks/{bad.id}/template", json={"body": powers_template(answer="B")})

    result = client.post(
        "/api/panel/templates/accept", json={"exam": "matura-podstawowa", "topic": "logarytmy"}
    ).json()

    assert result == {"accepted": [good.id], "failed": [bad.id]}
    assert session.get(TaskTemplate, good.id).review_status == "sprawdzone"
    assert session.get(TaskTemplate, good.id).reviewed_at is not None
    assert session.get(TaskTemplate, bad.id).review_status == "do-sprawdzenia"


def test_task_left_without_variant_is_not_accepted_with_the_topic(client, session):
    task = make_task(session, **POWERS)
    client.put(f"/api/panel/tasks/{task.id}/template", json={"body": powers_template()})

    details = client.post(f"/api/panel/tasks/{task.id}/template/without-variant").json()
    result = client.post(
        "/api/panel/templates/accept", json={"exam": "matura-podstawowa", "topic": "logarytmy"}
    ).json()

    assert details["review_status"] == "bez-wariantu"
    assert result == {"accepted": [], "failed": []}
    assert session.get(TaskTemplate, task.id).review_status == "bez-wariantu"


def test_tasks_of_one_sheet_are_listed_in_sheet_order(client, session):
    later = make_task(session, number=7)
    earlier = make_task(session, number=3)
    make_task(session, year=2025, number=1)

    listed = client.get("/api/panel/tasks", params={"sheet": "maj-2024-5-2023"}).json()
    exams = {exam["code"]: exam for exam in client.get("/api/panel/options").json()}

    assert [task["id"] for task in listed] == [earlier.id, later.id]
    assert {"code": "maj-2024-5-2023", "name": "Maj 2024, formuła 2023", "tasks": 2} in exams[
        "matura-podstawowa"
    ]["sheets"]
    assert client.get("/api/panel/tasks", params={"sheet": "maj-2024"}).status_code == 422


def test_name_of_mock_sheet_tells_the_month():
    assert sheet_name("Próbny", 2022, 12, 2023) == "Próbny grudzień 2022, formuła 2023"
    assert sheet_name("Maj", 2026, 5, 2023) == "Maj 2026, formuła 2023"
    assert sheet_name("Sierpień", 2020, 9, 2015) == "Sierpień 2020, formuła 2015"


def test_sheet_preview_lists_templates_of_that_sheet_only(client, session):
    task = make_task(session, **POWERS)
    other = make_task(session, **(POWERS | {"year": 2025}))
    for each in (task, other):
        client.put(f"/api/panel/tasks/{each.id}/template", json={"body": powers_template()})

    listed = client.get(
        "/api/panel/templates/preview",
        params={"exam": "matura-podstawowa", "sheet": f"maj-{task.year}-5-2023"},
    ).json()
    without_choice = client.get(
        "/api/panel/templates/preview", params={"exam": "matura-podstawowa"}
    )

    assert [item["task_id"] for item in listed] == [task.id]
    assert without_choice.status_code == 422


def test_comment_on_variant_is_listed_under_template(client, session):
    task = make_task(session, **POWERS)
    client.put(f"/api/panel/tasks/{task.id}/template", json={"body": powers_template()})

    comments = client.post(
        f"/api/panel/tasks/{task.id}/template/comments",
        json={"variant": {"a": 3, "b": 5, "c": 8}, "text": "  odpowiedź D się powtarza  "},
    ).json()

    assert [(item["variant"], item["text"], item["done"]) for item in comments] == [
        ({"a": 3, "b": 5, "c": 8}, "odpowiedź D się powtarza", False)
    ]
    assert client.get(f"/api/panel/tasks/{task.id}/template").json()["comments"] == comments


def test_comment_on_whole_template_is_told_apart_from_original(client, session):
    task = make_task(session, **POWERS)
    client.put(f"/api/panel/tasks/{task.id}/template", json={"body": powers_template()})
    url = f"/api/panel/tasks/{task.id}/template/comments"

    client.post(url, json={"text": "treść za długa"})
    comments = client.post(
        url, json={"variant": {"a": 3}, "whole_template": True, "text": "zawsze ta sama odpowiedź"}
    ).json()

    assert [(item["variant"], item["whole_template"]) for item in comments] == [
        (None, False),
        (None, True),
    ]
    assert client.get("/api/panel/tasks").json()[0]["open_comments"] == 2


def test_empty_comment_is_rejected(client, session):
    task = make_task(session, **POWERS)
    client.put(f"/api/panel/tasks/{task.id}/template", json={"body": powers_template()})

    response = client.post(f"/api/panel/tasks/{task.id}/template/comments", json={"text": " "})

    assert response.status_code == 422
    assert response.json()["detail"] == ["Komentarz jest pusty."]


def test_task_list_counts_and_filters_by_open_comments(client, session):
    commented = make_task(session, **POWERS)
    fixed = make_task(session, **POWERS, number=6)
    for task in (commented, fixed):
        client.put(f"/api/panel/tasks/{task.id}/template", json={"body": powers_template()})
        client.post(f"/api/panel/tasks/{task.id}/template/comments", json={"text": "za duże liczby"})
    [comment] = client.get(f"/api/panel/tasks/{fixed.id}/template").json()["comments"]

    marked = client.patch(f"/api/panel/template-comments/{comment['id']}", json={"done": True})

    assert marked.json()[0]["done"] is True
    counts = {item["id"]: item["open_comments"] for item in client.get("/api/panel/tasks").json()}
    assert (counts[commented.id], counts[fixed.id]) == (1, 0)
    listed = client.get("/api/panel/tasks", params={"commented": True}).json()
    assert [item["id"] for item in listed] == [commented.id]
    without = client.get("/api/panel/tasks", params={"commented": False}).json()
    assert [item["id"] for item in without] == [fixed.id]
