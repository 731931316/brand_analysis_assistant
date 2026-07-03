from pathlib import Path

from app.core.config import resolve_database_url
from app.db.session import ensure_sqlite_parent_dir


def test_ensure_sqlite_parent_dir_creates_runtime(tmp_path: Path) -> None:
    database_url = resolve_database_url(
        "sqlite:///runtime/test.db",
        project_root=tmp_path,
    )

    ensure_sqlite_parent_dir(database_url)

    assert (tmp_path / "runtime").is_dir()

