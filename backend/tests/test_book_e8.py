from sqlalchemy import select

from app.book_e8 import NUMBERS, STATIONS
from app.models import Exam, Profile, Topic
from app.profile import studied_topics
from tests.test_practice import COOKIE, account, client  # noqa: F401


PANEL = {"Authorization": "Bearer haslo-panelu"}


def mark(client, account, numbers):
    return client.put(
        f"/api/panel/students/{account.id}/topics", json={"topics": {"e8": numbers}}, headers=PANEL
    )


def test_every_e8_station_can_be_done_from_the_book(session):
    stations = session.scalars(select(Topic.code).join(Exam).where(Exam.code == "e8")).all()

    assert set(STATIONS) == set(stations)
    assert all(needed and set(needed) <= NUMBERS for needed in STATIONS.values())
    assert NUMBERS - {number for needed in STATIONS.values() for number in needed} == {
        "5.4",
        "8.1",
    }


def test_station_is_done_only_with_all_its_book_topics(client, session, account):
    mark(client, account, ["6.1"])
    assert studied_topics(session, account.id, "e8") == []

    mark(client, account, ["6.1", "6.2"])
    assert studied_topics(session, account.id, "e8") == ["bryly"]

    mark(client, account, ["6.2"])
    assert studied_topics(session, account.id, "e8") == []


def test_areas_and_perimeters_do_not_wait_for_circles(client, session, account):
    mark(client, account, ["5.2", "5.3"])

    assert studied_topics(session, account.id, "e8") == ["dlugosci-i-obwody", "pola"]


def test_proofs_are_saved_but_finish_no_station(client, session, account):
    response = mark(client, account, ["8.1"])

    assert response.json() == {"studied_topics": {"e8": ["8.1"]}}
    assert session.get(Profile, account.id).studied_topics == {"e8": ["8.1"]}
    assert studied_topics(session, account.id, "e8") == []


def test_book_lists_eight_chapters(client, account):
    book = client.get("/api/book/e8", headers=COOKIE).json()

    assert len(book["chapters"]) == 8
    assert book["chapters"][0]["topics"][2] == {"number": "1.3", "title": "Ułamki"}
    assert book["stations"]["bryly"] == ["6.1", "6.2"]
