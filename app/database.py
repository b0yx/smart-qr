from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine, make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


def _create_engine(database_url: str) -> Engine:
    """Create an engine with backend-specific connection options."""
    url = _normalize_database_url(database_url)
    connect_args: dict[str, bool] = {}

    if url.get_backend_name() == "sqlite":
        connect_args["check_same_thread"] = False

    return create_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )


def _normalize_database_url(database_url: str) -> URL:
    """Use the installed Psycopg 3 driver for unqualified PostgreSQL URLs."""
    url = make_url(database_url)
    if url.drivername == "postgresql":
        return url.set(drivername="postgresql+psycopg")
    return url


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


engine = _create_engine(settings.database_url)

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """Provide a request-scoped database session."""
    with SessionLocal() as session:
        yield session
