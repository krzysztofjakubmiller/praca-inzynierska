import re

from app.main import app

PANEL = {"Authorization": "Bearer haslo-panelu"}

# Strony bez logowania: konto, ankieta, analiza arkuszy, zadanie na próbę z wizytówki i arkusz
# diagnostyczny.
# Odczyt wpisanego wyniku nie zagląda do bazy.
PUBLIC = (
    "/api/account",
    "/api/survey",
    "/api/analiza",
    "/api/practice/demo",
    "/api/diagnostic",
)
# Lista notatek jest otwarta, a treść i zadania tylko w przykładowych, co sprawdza test_theory.
PUBLIC_PATHS = (
    "/api/health",
    "/api/practice/read",
    "/api/theory/{exam}",
    "/api/theory/{exam}/{topic}",
    "/api/theory/{exam}/{topic}/{slug}",
    "/api/theory/exercises/{key}/check",
    # Zamiast logowania klucz z maila, co sprawdza test_weekly.
    "/api/weekly/confirm",
    "/api/weekly/reports/{key}",
    "/api/weekly/reports/{key}/off",
)


def test_everything_else_needs_an_account_or_the_panel_password(client):
    del client.headers["Authorization"]
    closed = [
        (method, re.sub(r"{[^}]+}", "1", path))
        for path, methods in app.openapi()["paths"].items()
        for method in methods
        if not path.startswith(PUBLIC) and path not in PUBLIC_PATHS
    ]

    assert len(closed) > 50
    for method, path in closed:
        assert client.request(method, path).status_code == 401, f"{method} {path}"


def test_accepts_correct_panel_password(client):
    assert client.get("/api/panel/access", headers=PANEL).status_code == 204


def test_rejects_wrong_panel_password(client):
    response = client.get("/api/panel/options", headers={"Authorization": "Bearer zle-haslo"})

    assert response.status_code == 401
    assert response.json() == {"detail": ["Złe hasło panelu."]}


def test_panel_is_closed_when_panel_password_is_not_set(client, monkeypatch):
    monkeypatch.delenv("PANEL_PASSWORD")

    assert client.get("/api/panel/options", headers=PANEL).status_code == 401


def test_health_works_without_password(client):
    assert client.get("/api/health", headers={"Authorization": ""}).status_code == 200
