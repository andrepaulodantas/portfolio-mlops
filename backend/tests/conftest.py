"""Shared pytest fixtures with an isolated SQLite database."""

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    db_path = tmp_path / "pulseml-test.db"
    monkeypatch.setenv("PULSEML_DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("PULSEML_SEED_ON_STARTUP", "true")

    from app.config import Settings
    from app import config as config_module
    from app import database as database_module

    test_settings = Settings()
    config_module.settings = test_settings
    database_module.settings = test_settings

    engine = create_engine(
        test_settings.database_url,
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:  # type: ignore[no-untyped-def]
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    database_module.engine = engine
    database_module.SessionLocal = testing_session

    from app.database import Base, get_db
    from app.main import app

    def override_get_db() -> Generator[Session, None, None]:
        session = testing_session()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
