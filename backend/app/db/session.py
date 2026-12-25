"""SQLAlchemy engine, session factory, and FastAPI DB dependency."""

from collections.abc import Generator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import Settings, get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def build_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy engine configured for SQLite or PostgreSQL."""
    connect_args = (
        {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    )
    return create_engine(database_url, pool_pre_ping=True, connect_args=connect_args)


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a configured sessionmaker bound to the given engine."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db(engine: Engine) -> None:
    """Create database tables for the initial foundation models."""
    # Import models so metadata is registered before create_all
    import app.db.models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def check_db_connectivity(db: Session) -> bool:
    """Verify that the database connection responds to a lightweight query."""
    try:
        db.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


_default_settings: Settings = get_settings()
engine: Engine = build_engine(_default_settings.database_url)
SessionLocal: sessionmaker[Session] = build_session_factory(engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
