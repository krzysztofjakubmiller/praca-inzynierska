import os
import secrets

from fastapi import Cookie, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts import COOKIE, valid_session
from app.db import get_session
from app.models import Account

bearer = HTTPBearer(auto_error=False)


# Bez zmiennej PANEL_PASSWORD nie wejdzie nikt, więc pominięta konfiguracja na serwerze niczego
# nie otwiera.
def password_matches(credentials: HTTPAuthorizationCredentials | None) -> bool:
    password = os.environ.get("PANEL_PASSWORD", "")
    given = credentials.credentials if credentials else ""
    # compare_digest porównuje w stałym czasie, więc z czasu odpowiedzi nie da się zgadywać hasła.
    return bool(password) and secrets.compare_digest(given.encode(), password.encode())


# Panel wymaga hasła i zalogowanego konta z rolą administratora. Pierwszego administratora nie
# ma kto wyznaczyć, więc dopóki nie ma żadnego, wystarcza samo hasło.
def require_admin(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    token: str | None = Cookie(default=None, alias=COOKIE),
    session: Session = Depends(get_session),
):
    if not password_matches(credentials):
        raise HTTPException(status_code=401, detail=["Złe hasło panelu."])
    if session.scalar(select(Account.id).where(Account.is_admin).limit(1)) is None:
        return
    login_session = valid_session(session, token)
    if login_session is None or not session.get(Account, login_session.account_id).is_admin:
        raise HTTPException(
            status_code=403, detail=["Zaloguj się na konto z rolą administratora."]
        )
