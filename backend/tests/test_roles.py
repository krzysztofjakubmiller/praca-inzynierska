from datetime import UTC, datetime, timedelta

from app.accounts import token_hash
from app.models import Account, LoginSession

ROLES = "/api/panel/roles"


def add_account(session, email, **roles):
    account = Account(email=email, **roles)
    session.add(account)
    session.flush()
    session.add(
        LoginSession(
            token_hash=token_hash(email),
            account_id=account.id,
            expires_at=datetime.now(UTC) + timedelta(days=14),
        )
    )
    session.flush()
    return account


def give(client, email, is_admin=False, is_tutor=False, **kwargs):
    body = {"email": email, "is_admin": is_admin, "is_tutor": is_tutor}
    return client.put(ROLES, json=body, **kwargs)


def logged_in(email):
    return {"Cookie": f"session={email}"}


def test_one_account_can_have_both_roles(client, session):
    add_account(session, "ola@example.com")
    add_account(session, "jan@example.com")

    assert give(client, " Ola@Example.com ", is_admin=True, is_tutor=True).status_code == 204

    assert client.get(ROLES, headers=logged_in("ola@example.com")).json() == [
        {
            "email": "ola@example.com",
            "label": "ola@example.com",
            "is_admin": True,
            "is_tutor": True,
        }
    ]


def test_role_needs_an_existing_account(client):
    response = give(client, "nikt@example.com", is_admin=True)

    assert response.status_code == 404
    assert response.json()["detail"] == ["Nie ma konta z tym adresem."]


def test_password_is_enough_only_before_the_first_admin(client, session):
    add_account(session, "ola@example.com")
    assert client.get(ROLES).status_code == 200

    give(client, "ola@example.com", is_admin=True)

    assert client.get(ROLES).status_code == 403
    assert client.get(ROLES, headers=logged_in("ola@example.com")).status_code == 200


def test_tutor_does_not_open_the_panel(client, session):
    add_account(session, "ola@example.com", is_admin=True)
    add_account(session, "jan@example.com", is_tutor=True)

    response = client.get(ROLES, headers=logged_in("jan@example.com"))

    assert response.status_code == 403
    assert response.json()["detail"] == ["Zaloguj się na konto z rolą administratora."]


def test_admin_still_needs_the_password(client, session):
    add_account(session, "ola@example.com", is_admin=True)
    del client.headers["Authorization"]

    assert client.get(ROLES, headers=logged_in("ola@example.com")).status_code == 401
