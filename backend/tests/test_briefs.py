import pytest

from app import briefs
from app.grading import GradingUnavailable, Reply
from app.models import Account, Solution
# Fikstury: pytest szuka ich w przestrzeni nazw modułu, więc wystarczy import.
from tests.test_practice import COOKIE, account, add_help, client  # noqa: F401
from tests.test_sheets import PANEL
from tests.test_task import make_task

CONTENT = {
    "can": ["Liczy deltę."],
    "needs_work": [{"topic": "Funkcja kwadratowa", "problem": "Gubi minus przy $-b$."}],
    "next_step": "Trzy równania z ujemnym $b$.",
}


@pytest.fixture
def sent(monkeypatch):
    texts = []

    def fake_ask(system, messages, schema):
        texts.append(messages[0]["content"])
        return Reply(CONTENT["next_step"], "model-briefu", [], 1, 1, 0.001, 1, CONTENT)

    monkeypatch.setattr(briefs, "ask", fake_ask)
    return texts


def get(client, account):
    return client.get(f"/api/panel/briefs/{account.id}", headers=PANEL).json()


def write(client, account):
    return client.post(f"/api/panel/briefs/{account.id}", headers=PANEL)


def test_brief_takes_only_talks_since_the_last_one(client, account, session, sent):
    first = make_task(session, number=1, content="Pierwsze zadanie")
    second = make_task(session, number=2, content="Drugie zadanie")
    add_help(session, account, first, "pytanie")
    add_help(session, account, first, "rozwiazanie")
    session.add(Solution(account_id=account.id, task_id=first.id, mode="cwiczenie", points=0))
    session.flush()
    assert get(client, account) == {"new_talks": 1, "briefs": []}

    result = write(client, account).json()

    assert result["new_talks"] == 0
    assert (result["briefs"][0]["talks"], result["briefs"][0]["can"]) == (1, CONTENT["can"])
    assert "Pierwsze zadanie" in sent[0]
    assert "Uczeń: Jak zacząć?" in sent[0]
    assert f"Ostatni wynik: 0 z {first.max_points} pkt" in sent[0]

    add_help(session, account, second, "pytanie")
    assert len(write(client, account).json()["briefs"]) == 2
    assert "Drugie zadanie" in sent[1]
    assert "Pierwsze zadanie" not in sent[1]


def test_long_history_is_split_between_briefs(client, account, session, sent, monkeypatch):
    monkeypatch.setattr(briefs, "QUESTIONS_LIMIT", 2)
    for number in (1, 2, 3):
        add_help(session, account, make_task(session, number=number), "pytanie")

    assert write(client, account).json()["new_talks"] == 1
    assert write(client, account).json()["new_talks"] == 0


def test_brief_about_a_theory_exercise(client, account, session, sent):
    task = make_task(session, number=1)
    for key in ("wspolne/fundamenty/ulamki/1", "wspolne/fundamenty/nie-ma/1"):
        request = add_help(session, account, task, "pytanie")
        request.task_id, request.exercise_key = None, key
    session.flush()

    assert write(client, account).json()["briefs"][0]["talks"] == 2
    assert "(notatka)" in sent[0]
    assert "Zadanie z notatki, której już nie ma." in sent[0]


def test_nothing_is_saved_without_talks_or_an_answer(client, account, session, sent, monkeypatch):
    assert write(client, account).status_code == 409
    assert sent == []

    def no_answer(*args, **kwargs):
        raise GradingUnavailable

    monkeypatch.setattr(briefs, "ask", no_answer)
    add_help(session, account, make_task(session, number=1), "pytanie")
    assert write(client, account).status_code == 503
    assert get(client, account) == {"new_talks": 1, "briefs": []}


def test_deleted_brief_gives_its_talks_back(client, account, session, sent):
    add_help(session, account, make_task(session, number=1), "pytanie")
    brief = write(client, account).json()["briefs"][0]
    other = Account(email="inny@example.com", password_hash="skrot")
    session.add(other)
    session.flush()

    path = f"/api/panel/briefs/{{}}/{brief['id']}"
    assert client.delete(path.format(other.id), headers=PANEL).status_code == 404
    assert client.delete(path.format(account.id), headers=PANEL).json() == {
        "new_talks": 1,
        "briefs": [],
    }


def test_student_cannot_see_briefs(client, account):
    path = f"/api/panel/briefs/{account.id}"
    assert client.get(path, headers=COOKIE).status_code == 401
    assert client.post(path, headers=COOKIE).status_code == 401
    assert client.delete(f"{path}/1", headers=COOKIE).status_code == 401
