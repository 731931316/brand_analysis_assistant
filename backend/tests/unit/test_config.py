from pathlib import Path

from app.core.config import PROJECT_ROOT, resolve_database_url


def test_sqlite_relative_path_resolves_to_project_runtime() -> None:
    resolved = resolve_database_url("sqlite:///runtime/fabric_assistant.db")

    assert resolved == f"sqlite:///{PROJECT_ROOT / 'runtime' / 'fabric_assistant.db'}"


def test_sqlite_absolute_path_is_preserved() -> None:
    absolute_path = Path("/tmp/fabric_assistant.db")

    assert resolve_database_url(f"sqlite:///{absolute_path}") == f"sqlite:///{absolute_path}"

