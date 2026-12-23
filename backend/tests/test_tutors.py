from datetime import UTC, datetime, timedelta

import pytest

from app.accounts import token_hash
from app.models import Account, LoginSession, TutorCode


@pytest.fixture
def client(client):
    del client.headers["Authorization"]
    return client


def logged_in(session, email, is_tutor=False):
    account = Account(email=email, password_hash="skrot", is_tutor=is_tutor)
    session.add(account)
    session.flush()
    key = f"sesja-{email}"
    session.add(
        LoginSession(
            token_hash=token_hash(key),
            account_id=account.id,
            expires_at=datetime.now(UTC) + timedelta(days=14),
        )
    )
    session.flush()
    return account, {"Cookie": f"session={key}"}


@pytest.fixture
def tutor(session):
    return logged_in(session, "korepetytor@example.com", is_tutor=True)


@pytest.fixture
def student(session):
    return logged_in(session, "uczen@example.com")


def new_code(client, tutor):
    return client.post("/api/tutor/code", headers=tutor[1]).json()["code"]


def link(client, student, code):
    return client.post("/api/tutor/link", json={"code": code}, headers=student[1])


def test_student_joins_the_tutor_with_a_code(client, tutor, student):
    code = new_code(client, tutor)

    response = link(client, student, code.lower())

    assert response.json() == {"tutor": "korepetytor@example.com"}
    assert client.get("/api/tutor/link", headers=student[1]).json() == {
        "tutor": "korepetytor@example.com"
    }
    assert client.get("/api/tutor/students", headers=tutor[1]).json() == [
        {"id": student[0].id, "label": "uczen@example.com", "nickname": None}
    ]


def test_code_works_once(client, session, tutor, student):
    code = new_code(client, tutor)
    link(client, student, code)
    other = logged_in(session, "drugi@example.com")

    response = link(client, other, code)

    assert response.status_code == 400
    assert response.json()["detail"] == ["Zły albo nieaktualny kod."]


def test_new_code_cancels_the_previous_one(client, tutor, student):
    first = new_code(client, tutor)
    second = new_code(client, tutor)

    assert link(client, student, first).status_code == 400
    assert link(client, student, second).status_code == 200


def test_code_expires_after_a_day(client, session, tutor, student):
    code = new_code(client, tutor)
    session.get(TutorCode, tutor[0].id).expires_at = datetime.now(UTC) - timedelta(seconds=1)

    assert link(client, student, code).status_code == 400


def test_only_a_tutor_makes_codes(client, student):
    response = client.post("/api/tutor/code", headers=student[1])

    assert response.status_code == 403
    assert response.json()["detail"] == ["To konto nie ma roli korepetytora."]


def test_tutor_cannot_be_their_own_student(client, tutor):
    response = link(client, tutor, new_code(client, tutor))

    assert response.json()["detail"] == ["To Twój własny kod."]


def test_guessing_codes_is_limited(client, student):
    for _ in range(10):
        link(client, student, "ZLYKOD")

    assert link(client, student, "ZLYKOD").status_code == 429


def test_tutor_names_the_student_and_detaching_forgets_the_name(client, tutor, student):
    link(client, student, new_code(client, tutor))
    url = f"/api/tutor/students/{student[0].id}"

    client.put(f"{url}/nickname", json={"nickname": "  Ola z 3b "}, headers=tutor[1])
    assert client.get("/api/tutor/students", headers=tutor[1]).json()[0]["nickname"] == "Ola z 3b"

    client.delete(url, headers=tutor[1])
    assert client.get("/api/tutor/students", headers=tutor[1]).json() == []
    assert student[0].nickname is None


def test_student_detaches_the_tutor(client, tutor, student):
    link(client, student, new_code(client, tutor))

    client.delete("/api/tutor/link", headers=student[1])

    assert client.get("/api/tutor/link", headers=student[1]).json() == {"tutor": None}
    assert client.get("/api/tutor/students", headers=tutor[1]).json() == []


def test_tutor_sees_only_own_students(client, session, tutor, student):
    other_tutor = logged_in(session, "inny@example.com", is_tutor=True)
    link(client, student, new_code(client, tutor))

    response = client.delete(f"/api/tutor/students/{student[0].id}", headers=other_tutor[1])

    assert response.status_code == 404
    assert client.get("/api/tutor/students", headers=other_tutor[1]).json() == []


def test_tutor_reads_details_of_own_student_only(client, session, tutor, student):
    link(client, student, new_code(client, tutor))
    other = logged_in(session, "obcy@example.com")
    base = f"/api/tutor/students/{student[0].id}"

    assert client.get(base, headers=tutor[1]).json()["exams"] == []
    assert client.get(f"{base}/stats/matura-podstawowa", headers=tutor[1]).status_code == 200
    assert client.get(f"{base}/sheets/matura-podstawowa", headers=tutor[1]).json() == []
    assert client.get(f"{base}/briefs", headers=tutor[1]).json() == {"new_talks": 0, "briefs": []}
    for path in ("", "/stats/matura-podstawowa", "/sheets/matura-podstawowa", "/briefs"):
        url = f"/api/tutor/students/{other[0].id}{path}"
        assert client.get(url, headers=tutor[1]).status_code == 404


def test_tutor_marks_studied_topics_of_own_student(client, session, tutor, student):
    link(client, student, new_code(client, tutor))
    client.put(
        "/api/profile",
        json={
            **client.get("/api/profile", headers=student[1]).json(),
            "exams": ["matura-podstawowa"],
        },
        headers=student[1],
    )
    base = f"/api/tutor/students/{student[0].id}"
    details = client.get(base, headers=tutor[1]).json()
    code = details["topics"]["matura-podstawowa"][0]["code"]

    saved = client.put(
        f"{base}/topics", json={"topics": {"matura-podstawowa": [code]}}, headers=tutor[1]
    )
    other = logged_in(session, "obcy2@example.com")
    foreign = client.put(
        f"/api/tutor/students/{other[0].id}/topics",
        json={"topics": {"matura-podstawowa": [code]}},
        headers=tutor[1],
    )

    assert saved.json() == {"studied_topics": {"matura-podstawowa": [code]}}
    assert client.get(base, headers=tutor[1]).json()["studied_topics"] == {
        "matura-podstawowa": [code]
    }
    assert foreign.status_code == 404


def test_tutor_sees_student_name_with_email(client, session, tutor, student):
    link(client, student, new_code(client, tutor))
    student[0].name = "Ola"
    session.commit()

    rows = client.get("/api/tutor/students", headers=tutor[1]).json()

    assert rows[0]["label"] == "Ola (uczen@example.com)"


def test_only_a_tutor_with_admin_role_reads_student_ai_data(client, session, tutor, student):
    link(client, student, new_code(client, tutor))
    address = f"/api/tutor/students/{student[0].id}/data"

    assert client.get(address, headers=tutor[1]).status_code == 403

    tutor[0].is_admin = True
    session.commit()
    data = client.get(address, headers=tutor[1]).json()

    assert data["summary"]["id"] == student[0].id
    assert (data["requests"], data["days"]) == ([], [])
    assert client.get("/api/tutor/students/0/data", headers=tutor[1]).status_code == 404
