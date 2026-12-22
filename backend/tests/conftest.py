import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.db import get_session
from app.main import app
from app.seed import seed

LOCAL_DATABASE_URL = "postgresql+psycopg://matma:matma@localhost:5432/matma"
# Numer procesu w nazwie, bo dwa uruchomienia testów naraz kasowałyby sobie wspólną bazę.
TEST_DATABASE = f"matma_test_{os.getpid()}"
TEST_DATABASE_URL = f"postgresql+psycopg://matma:matma@localhost:5432/{TEST_DATABASE}"


@pytest.fixture(scope="session")
def engine():
    # Przy każdym uruchomieniu testów świeża baza, zbudowana tymi samymi migracjami co prawdziwa.
    admin = create_engine(LOCAL_DATABASE_URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"drop database if exists {TEST_DATABASE} with (force)"))
        connection.execute(text(f"create database {TEST_DATABASE}"))

    config = Config(Path(__file__).parent.parent / "alembic.ini")
    config.set_main_option("sqlalchemy.url", TEST_DATABASE_URL)
    command.upgrade(config, "head")

    engine = create_engine(TEST_DATABASE_URL)
    with Session(engine) as session:
        seed(session)
        session.commit()
    yield engine
    engine.dispose()
    with admin.connect() as connection:
        connection.execute(text(f"drop database {TEST_DATABASE} with (force)"))
    admin.dispose()


@pytest.fixture(autouse=True)
def no_ai_key(monkeypatch):
    # Testy nigdy nie wysyłają prawdziwych zapytań do modeli, nawet gdy klucz jest w systemie.
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)


@pytest.fixture
def session(engine):
    # Każdy test działa w transakcji cofanej na końcu, więc nie zostawia po sobie danych.
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(session, monkeypatch):
    monkeypatch.setenv("PANEL_PASSWORD", "haslo-panelu")
    app.dependency_overrides[get_session] = lambda: session
    # Większość testów dotyczy panelu, więc domyślnie klient wysyła hasło panelu.
    # Ciasteczko sesji ma flagę Secure, więc klient odsyła je tylko pod adresem https.
    yield TestClient(
        app, base_url="https://testserver", headers={"Authorization": "Bearer haslo-panelu"}
    )
    app.dependency_overrides.clear()
