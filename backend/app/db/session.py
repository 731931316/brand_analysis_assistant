from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import Pool

from app.core.config import get_settings


def ensure_sqlite_parent_dir(database_url: str) -> None:
    sqlite_prefix = "sqlite:///"
    if not database_url.startswith(sqlite_prefix) or database_url == "sqlite:///:memory:":
        return

    sqlite_path = Path(database_url.removeprefix(sqlite_prefix))
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)


def create_database_engine(
    database_url: str | None = None,
    poolclass: type[Pool] | None = None,
) -> Engine:
    url = database_url or get_settings().database_url
    ensure_sqlite_parent_dir(url)
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine_kwargs = {"connect_args": connect_args, "future": True}
    if poolclass is not None:
        engine_kwargs["poolclass"] = poolclass
    return create_engine(url, **engine_kwargs)


engine = create_database_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db_session() -> Generator[Session, None, None]:
    with SessionLocal() as session:
        yield session
