"""Shared pytest fixtures using an isolated temporary SQLite database."""

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import build_engine, build_session_factory, get_db, init_db
from app.main import create_app


@pytest.fixture()
def db_session(tmp_path: Path) -> Generator[Session, None, None]:
    """Provide an isolated SQLite session per test."""
    db_file = tmp_path / "test_sakhie.db"
    test_engine = build_engine(f"sqlite:///{db_file}")
    init_db(test_engine)
    session_factory = build_session_factory(test_engine)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        test_engine.dispose()


@pytest.fixture()
def client(tmp_path: Path) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient wired to an isolated SQLite database in Mock Mode."""
    db_file = tmp_path / "test_api.db"
    db_url = f"sqlite:///{db_file}"
    test_settings = Settings(
        app_env="test",
        sakhie_mock_mode=True,
        database_url=db_url,
    )
    test_engine = build_engine(db_url)
    init_db(test_engine)
    session_factory = build_session_factory(test_engine)

    app = create_app(custom_settings=test_settings)
    app.dependency_overrides[get_settings] = lambda: test_settings

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    test_engine.dispose()
