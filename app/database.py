from collections.abc import Generator
from sqlite3 import Connection as SQLiteConnection

from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL, Engine, make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import ConnectionPoolEntry

from app.config import settings


def _create_engine(database_url: str) -> Engine:
    """Create an engine with backend-specific connection options."""
    url = _normalize_database_url(database_url)
    connect_args: dict[str, bool] = {}

    if url.get_backend_name() == "sqlite":
        connect_args["check_same_thread"] = False

    database_engine = create_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )
    if url.get_backend_name() == "sqlite":
        event.listen(database_engine, "connect", _enable_sqlite_foreign_keys)
    return database_engine


def _enable_sqlite_foreign_keys(
    dbapi_connection: SQLiteConnection,
    connection_record: ConnectionPoolEntry,
) -> None:
    """Keep SQLite development behavior aligned with PostgreSQL constraints."""
    del connection_record
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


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
