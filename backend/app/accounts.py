import hashlib
import os
import secrets
import smtplib
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from pydantic import BaseModel
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import mail
from app.db import get_session
from app.models import Account, Attempt, LoginSession, PasswordLink, Registration, Visit

router = APIRouter(prefix="/api/account")

# Minimum z zaleceń OWASP. Domyślne 64 MB biblioteki przy kilku logowaniach naraz zapchałoby
# backend, który ma 512 MB pamięci.
hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)

# Identyfikator klienta jest jawny: Google wymaga go w kodzie każdej strony z przyciskiem.
GOOGLE_CLIENT_ID = "991477956168-0mjjmbp7o2lgkq9iqjrv8v49e4g03b8k.apps.googleusercontent.com"

SESSION_LENGTH = timedelta(days=14)
COOKIE = "session"
# Przy testach na telefonie serwer lokalny działa po zwykłym http, a ciasteczka z Secure
# przeglądarka zapisuje tylko przy https. Na produkcji tej zmiennej nie ma.
SECURE_COOKIE = os.environ.get("LOCAL_HTTP_COOKIE") != "1"
REGISTRATION_LENGTH = timedelta(hours=24)
PASSWORD_LINK_LENGTH = timedelta(hours=1)

# Limity prób: nieudane logowania na 15 minut, wysłane maile na godzinę. Pierwsza liczba dotyczy
# jednego adresu e-mail, druga jednego adresu IP.
LOGIN_WINDOW = timedelta(minutes=15)
LOGIN_LIMITS = (10, 30)
MAIL_WINDOW = timedelta(hours=1)
MAIL_LIMITS = (3, 10)


class Credentials(BaseModel):
    email: str
    password: str


TERMS_NOT_ACCEPTED = "Zaakceptuj regulamin i politykę prywatności."


class NewAccount(Credentials):
    accepted_terms: bool
    access_code: str = ""
    name: str = ""


class AccountName(BaseModel):
    name: str


NAME_LENGTH = 60


# Pusta nazwa to brak nazwy, wtedy aplikacja pokazuje sam adres.
def clean_name(name: str) -> str | None:
    return name.strip()[:NAME_LENGTH] or None


# Kod dostępu i zgoda są potrzebne tylko wtedy, gdy logowanie przez Google zakłada nowe konto.
class GoogleCredential(BaseModel):
    credential: str
    access_code: str = ""
    accepted_terms: bool = False


class LinkKey(BaseModel):
    key: str


class EmailAddress(BaseModel):
    email: str


class NewPassword(BaseModel):
    key: str
    password: str


# Konto założone przez Google nie ma obecnego hasła, więc current_password bywa puste.
class PasswordChange(BaseModel):
    current_password: str | None
    new_password: str


def normalized(email: str) -> str:
    return email.strip().lower()


def email_problems(email: str) -> list[str]:
    local, _, domain = email.partition("@")
    if (
        not local
        or not domain
        or "@" in domain
        or "." not in domain
        # Nasza poczta nie obsługuje takich adresów, najczęściej to literówka z polską literą.
        or not email.isascii()
        or len(email) > 254
        or any(character.isspace() for character in email)
    ):
        return ["Niepoprawny adres e-mail."]
    return []


def credential_problems(email: str, password: str) -> list[str]:
    return email_problems(email) + password_problems(password)


def password_problems(password: str) -> list[str]:
    if len(password) < 12:
        return ["Hasło musi mieć co najmniej 12 znaków."]
    if len(password) > 128:
        return ["Hasło może mieć najwyżej 128 znaków."]
    return []


def password_matches(password: str, password_hash: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


# Według dokumentacji Google adres jest pewny tylko w kontach Gmail i firmowych (pole hd).
# Przy innych adresach właściciel mógł się zmienić od założenia konta Google.
def google_owns_email(email: str, claims: dict) -> bool:
    return email.endswith("@gmail.com") or bool(claims.get("hd"))


# Adres strony do linków w mailach; lokalnie serwer deweloperski Vite.
def frontend_url() -> str:
    return os.environ.get("FRONTEND_URL", "http://localhost:5173")


# Wysyłka idzie przed zapisem w bazie, więc gdy się nie uda, nie zostaje link, którego nikt
# nie dostał.
def send_or_fail(to: str, subject: str, text: str):
    try:
        mail.send_email(to, subject, text)
    except (smtplib.SMTPException, OSError):
        raise HTTPException(
            status_code=502, detail=["Nie udało się wysłać maila. Spróbuj za chwilę."]
        )


# Render podaje adres użytkownika jako pierwszy w X-Forwarded-For. Nagłówek da się podrobić,
# dlatego główną ochroną są limity na adres e-mail, a limit na IP jest dodatkowy.
def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host


def check_limits(session: Session, kind: str, window: timedelta, email: str, ip: str, limits):
    since = datetime.now(UTC) - window
    for key, limit in zip((email, ip), limits):
        count = session.scalar(
            select(func.count())
            .select_from(Attempt)
            .where(Attempt.kind == kind, Attempt.key == key, Attempt.created_at > since)
        )
        if count >= limit:
            raise HTTPException(
                status_code=429, detail=["Za dużo prób. Spróbuj ponownie za kilka minut."]
            )


# Zapis od razu z commitem, bo po nieudanym logowaniu zapytanie kończy się błędem.
def record_attempt(session: Session, kind: str, email: str, ip: str):
    session.execute(delete(Attempt).where(Attempt.created_at <= datetime.now(UTC) - MAIL_WINDOW))
    session.add_all([Attempt(kind=kind, key=email), Attempt(kind=kind, key=ip)])
    session.commit()


def send_limited_email(session: Session, request: Request, to: str, subject: str, text: str):
    ip = client_ip(request)
    check_limits(session, "mail", MAIL_WINDOW, to, ip, MAIL_LIMITS)
    send_or_fail(to, subject, text)
    record_attempt(session, "mail", to, ip)


# Konto zakłada tylko ktoś, kto zna kod dostępu od właściciela. Bez kodu w ustawieniach serwera
# zakładanie kont jest wyłączone. Złe kody liczą się do limitu jak nieudane logowania, żeby kodu
# nie dało się zgadywać.
def check_access_code(session: Session, code: str, email: str, ip: str):
    expected = os.environ.get("ACCESS_PASSWORD")
    if not expected:
        raise HTTPException(status_code=403, detail=["Zakładanie kont jest teraz wyłączone."])
    if not code.strip():
        raise HTTPException(status_code=403, detail=["Żeby założyć konto, podaj kod dostępu."])
    check_limits(session, "logowanie", LOGIN_WINDOW, email, ip, LOGIN_LIMITS)
    if not secrets.compare_digest(code.strip().encode(), expected.encode()):
        record_attempt(session, "logowanie", email, ip)
        raise HTTPException(status_code=403, detail=["Zły kod dostępu."])


def failed_login(session: Session, email: str, ip: str, status: int, message: str):
    record_attempt(session, "logowanie", email, ip)
    return HTTPException(status_code=status, detail=[message])


# W bazie leży tylko skrót klucza, więc wyciek bazy albo kopii nie pozwala podszyć się pod
# użytkownika.
def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def set_session_cookie(response: Response, token: str):
    # HttpOnly: skrypt na stronie nie odczyta klucza. SameSite=Lax: cudze strony nie wyślą
    # ciasteczka w zapytaniu POST.
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(SESSION_LENGTH.total_seconds()),
        httponly=True,
        secure=SECURE_COOKIE,
        samesite="lax",
    )


def end_session(session: Session, token: str | None):
    if token:
        session.execute(delete(LoginSession).where(LoginSession.token_hash == token_hash(token)))


# Nowa sesja zastępuje tę, którą ta przeglądarka miała wcześniej; sesje na innych urządzeniach
# zostają. Przy okazji znikają wygasłe, żeby tabela nie rosła bez końca.
def start_session(
    session: Session, response: Response, account_id: int, previous_token: str | None
):
    end_session(session, previous_token)
    session.execute(delete(LoginSession).where(LoginSession.expires_at <= datetime.now(UTC)))
    token = secrets.token_urlsafe(32)
    session.add(
        LoginSession(
            token_hash=token_hash(token),
            account_id=account_id,
            expires_at=datetime.now(UTC) + SESSION_LENGTH,
        )
    )
    set_session_cookie(response, token)


def valid_session(session: Session, token: str | None) -> LoginSession | None:
    login_session = session.get(LoginSession, token_hash(token)) if token else None
    if login_session is None or login_session.expires_at <= datetime.now(UTC):
        return None
    return login_session


# Zapis najwyżej raz na 10 minut, a nie przy każdym zapytaniu.
def record_visit(session: Session, account_id: int, now: datetime):
    slot = now.replace(minute=now.minute // 10 * 10, second=0, microsecond=0)
    if session.get(Visit, (account_id, slot)) is None:
        # Strona wysyła kilka zapytań naraz, więc ten sam wiersz mogło już dodać inne z nich.
        session.execute(
            insert(Visit).values(account_id=account_id, slot=slot).on_conflict_do_nothing()
        )
        session.commit()


def current_account(
    response: Response,
    token: str | None = Cookie(default=None, alias=COOKIE),
    session: Session = Depends(get_session),
) -> Account:
    login_session = valid_session(session, token)
    if login_session is None:
        raise HTTPException(status_code=401, detail=["Nie zalogowano."])
    now = datetime.now(UTC)
    # Przedłużenie najwyżej raz na dzień, żeby nie zapisywać do bazy przy każdym zapytaniu.
    if login_session.expires_at < now + SESSION_LENGTH - timedelta(days=1):
        login_session.expires_at = now + SESSION_LENGTH
        session.commit()
        set_session_cookie(response, token)
    record_visit(session, login_session.account_id, now)
    return session.get(Account, login_session.account_id)


@router.post("/register", status_code=202)
def register(
    credentials: NewAccount, request: Request, session: Session = Depends(get_session)
):
    email = normalized(credentials.email)
    problems = credential_problems(email, credentials.password)
    if not credentials.accepted_terms:
        problems.append(TERMS_NOT_ACCEPTED)
    if problems:
        raise HTTPException(status_code=422, detail=problems)
    if session.scalar(select(Account).where(Account.email == email)):
        raise HTTPException(status_code=409, detail=["Konto z tym adresem już istnieje."])
    check_access_code(session, credentials.access_code, email, client_ip(request))
    key = secrets.token_urlsafe(32)
    send_limited_email(
        session,
        request,
        email,
        "Potwierdź adres e-mail",
        "Dzień dobry,\n\n"
        "żeby założyć konto w Matma po kolei, kliknij link:\n"
        f"{frontend_url()}/potwierdz-adres?klucz={key}\n\n"
        "Link jest ważny 24 godziny. Jeśli to nie Ty zakładasz konto, zignoruj tę wiadomość.\n",
    )
    now = datetime.now(UTC)
    # Ponowna rejestracja zastępuje poprzednią, więc działa tylko link z ostatniego maila.
    session.execute(
        delete(Registration).where(
            (Registration.email == email) | (Registration.expires_at <= now)
        )
    )
    session.add(
        Registration(
            email=email,
            password_hash=hasher.hash(credentials.password),
            name=clean_name(credentials.name),
            token_hash=token_hash(key),
            expires_at=now + REGISTRATION_LENGTH,
        )
    )
    session.commit()
    return {"email": email}


@router.post("/confirm", status_code=204)
def confirm_email(
    link: LinkKey,
    response: Response,
    token: str | None = Cookie(default=None, alias=COOKIE),
    session: Session = Depends(get_session),
):
    registration = session.scalar(
        select(Registration).where(Registration.token_hash == token_hash(link.key))
    )
    if registration is None or registration.expires_at <= datetime.now(UTC):
        raise HTTPException(
            status_code=400,
            detail=["Link wygasł albo został już użyty. Zarejestruj się jeszcze raz."],
        )
    # Formularz rejestracji nie przejdzie bez zaznaczonej zgody, więc moment wysłania formularza
    # jest momentem akceptacji regulaminu.
    account = Account(
        email=registration.email,
        password_hash=registration.password_hash,
        name=registration.name,
        terms_accepted_at=registration.created_at,
    )
    session.add(account)
    session.delete(registration)
    session.flush()
    start_session(session, response, account.id, token)
    session.commit()


@router.post("/login", status_code=204)
def log_in(
    credentials: Credentials,
    request: Request,
    response: Response,
    token: str | None = Cookie(default=None, alias=COOKIE),
    session: Session = Depends(get_session),
):
    email = normalized(credentials.email)
    ip = client_ip(request)
    check_limits(session, "logowanie", LOGIN_WINDOW, email, ip, LOGIN_LIMITS)
    account = session.scalar(select(Account).where(Account.email == email))
    if account is None and session.get(Registration, email):
        raise failed_login(
            session, email, ip, 401, "Potwierdź adres. Wysłaliśmy link na ten adres."
        )
    if account is None:
        raise failed_login(session, email, ip, 401, "Nie ma konta z tym adresem.")
    # 403, a nie 401, żeby strona logowania wiedziała, że ma pokazać przycisk „Dodaj hasło”.
    if account.password_hash is None:
        raise failed_login(
            session,
            email,
            ip,
            403,
            "To konto logowało się dotąd przez Google. Zaloguj się przez Google albo dodaj hasło.",
        )
    if not password_matches(credentials.password, account.password_hash):
        raise failed_login(session, email, ip, 401, "Złe hasło.")
    start_session(session, response, account.id, token)
    session.commit()


@router.post("/google", status_code=204)
def log_in_with_google(
    google: GoogleCredential,
    request: Request,
    response: Response,
    token: str | None = Cookie(default=None, alias=COOKIE),
    session: Session = Depends(get_session),
):
    # Biblioteka Google sprawdza podpis, wystawcę, ważność i to, że token jest dla naszej aplikacji.
    try:
        claims = id_token.verify_oauth2_token(
            google.credential, google_requests.Request(), GOOGLE_CLIENT_ID
        )
    except ValueError:
        raise HTTPException(status_code=401, detail=["Logowanie przez Google nie powiodło się."])
    if not claims.get("email_verified"):
        raise HTTPException(status_code=401, detail=["Google nie potwierdził tego adresu e-mail."])
    account = session.scalar(select(Account).where(Account.google_id == claims["sub"]))
    if account is None:
        email = normalized(claims["email"])
        account = session.scalar(select(Account).where(Account.email == email))
        if account is None:
            check_access_code(session, google.access_code, email, client_ip(request))
            if not google.accepted_terms:
                raise HTTPException(status_code=422, detail=[TERMS_NOT_ACCEPTED])
            account = Account(email=email, terms_accepted_at=datetime.now(UTC))
            session.add(account)
            # Google potwierdził adres, więc czekająca rejestracja hasłem nie jest już potrzebna.
            session.execute(delete(Registration).where(Registration.email == email))
        elif not google_owns_email(email, claims):
            raise HTTPException(
                status_code=409, detail=["Konto z tym adresem już istnieje. Zaloguj się hasłem."]
            )
        account.google_id = claims["sub"]
        session.flush()
    # Imię i nazwisko z Google jako jedna nazwa, tylko gdy konto jeszcze jej nie ma.
    if account.name is None:
        full = f"{claims.get('given_name', '')} {claims.get('family_name', '')}".strip()
        account.name = clean_name(full or claims.get("name", ""))
    start_session(session, response, account.id, token)
    session.commit()


@router.post("/password-link", status_code=204)
def send_password_link(
    address: EmailAddress, request: Request, session: Session = Depends(get_session)
):
    account = session.scalar(select(Account).where(Account.email == normalized(address.email)))
    if account is None:
        raise HTTPException(status_code=404, detail=["Nie ma konta z tym adresem."])
    key = secrets.token_urlsafe(32)
    send_limited_email(
        session,
        request,
        account.email,
        "Ustaw hasło",
        "Dzień dobry,\n\n"
        "żeby ustawić hasło do konta w Matma po kolei, kliknij link:\n"
        f"{frontend_url()}/nowe-haslo?klucz={key}\n\n"
        "Link jest ważny godzinę. Jeśli to nie Ty prosisz o hasło, zignoruj tę wiadomość.\n",
    )
    # Nowy link unieważnia poprzednie, więc działa tylko ten z ostatniego maila.
    session.execute(delete(PasswordLink).where(PasswordLink.account_id == account.id))
    session.add(
        PasswordLink(
            token_hash=token_hash(key),
            account_id=account.id,
            expires_at=datetime.now(UTC) + PASSWORD_LINK_LENGTH,
        )
    )
    session.commit()


# Ustawia hasło z linku: zapomniane albo pierwsze w koncie założonym przez Google. Sesje na
# innych urządzeniach zostają.
@router.post("/password", status_code=204)
def set_password(
    new: NewPassword,
    response: Response,
    token: str | None = Cookie(default=None, alias=COOKIE),
    session: Session = Depends(get_session),
):
    link = session.get(PasswordLink, token_hash(new.key))
    if link is None or link.expires_at <= datetime.now(UTC):
        raise HTTPException(
            status_code=400, detail=["Link wygasł albo został już użyty. Poproś o nowy."]
        )
    problems = password_problems(new.password)
    if problems:
        raise HTTPException(status_code=422, detail=problems)
    session.get(Account, link.account_id).password_hash = hasher.hash(new.password)
    session.delete(link)
    start_session(session, response, link.account_id, token)
    session.commit()


@router.post("/logout", status_code=204)
def log_out(
    response: Response,
    token: str | None = Cookie(default=None, alias=COOKIE),
    session: Session = Depends(get_session),
):
    end_session(session, token)
    session.commit()
    response.delete_cookie(COOKIE, httponly=True, secure=SECURE_COOKIE, samesite="lax")


@router.post("/change-password", status_code=204)
def change_password(
    change: PasswordChange,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    if account.password_hash is not None and not password_matches(
        change.current_password or "", account.password_hash
    ):
        raise HTTPException(status_code=401, detail=["Złe hasło."])
    problems = password_problems(change.new_password)
    if problems:
        raise HTTPException(status_code=422, detail=problems)
    account.password_hash = hasher.hash(change.new_password)
    session.commit()


@router.post("/logout-everywhere", status_code=204)
def log_out_everywhere(
    response: Response,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    session.execute(delete(LoginSession).where(LoginSession.account_id == account.id))
    session.commit()
    response.delete_cookie(COOKIE, httponly=True, secure=SECURE_COOKIE, samesite="lax")


@router.post("/delete", status_code=204)
def delete_account(
    address: EmailAddress,
    response: Response,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    # Wpisanie własnego adresu chroni przed usunięciem konta jednym przypadkowym kliknięciem.
    if normalized(address.email) != account.email:
        raise HTTPException(
            status_code=422, detail=["Wpisz adres swojego konta, żeby potwierdzić."]
        )
    # Sesje i linki do hasła znikają razem z kontem (klucze obce z ondelete="CASCADE").
    session.delete(account)
    session.commit()
    response.delete_cookie(COOKIE, httponly=True, secure=SECURE_COOKIE, samesite="lax")


@router.get("")
def account_details(account: Account = Depends(current_account)):
    return {
        "email": account.email,
        "name": account.name,
        "has_password": account.password_hash is not None,
    }


@router.put("/name")
def change_name(
    body: AccountName,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    account.name = clean_name(body.name)
    session.commit()
    return {"name": account.name}
