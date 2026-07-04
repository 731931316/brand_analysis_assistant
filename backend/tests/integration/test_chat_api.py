import json
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.scripts.seed_demo_data import seed_demo_data


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("LLM_PROVIDER", "fake")
    get_settings.cache_clear()

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()

    def override_session() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db_session] = override_session

    with TestClient(app) as test_client:
        yield test_client

    get_settings.cache_clear()


def parse_sse_events(body: str) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    for block in body.strip().split("\n\n"):
        lines = block.splitlines()
        event_name = lines[0].removeprefix("event: ")
        data = json.loads(lines[1].removeprefix("data: "))
        events.append((event_name, data))
    return events


def test_create_chat_session_api_accepts_empty_body(client: TestClient) -> None:
    response = client.post("/api/v1/chat/sessions")

    assert response.status_code == 200
    assert response.json()["session_id"].startswith("session_")


def test_stream_chat_message_api_returns_ordered_sse_events(client: TestClient) -> None:
    session_response = client.post("/api/v1/chat/sessions", json={"title": "Brand A"})
    session_id = session_response.json()["session_id"]

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages:stream",
        json={"message": "分析 Brand A 2025FW 针织卖什么"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse_sse_events(response.text)
    event_names = [event[0] for event in events]
    assert event_names[:3] == ["meta", "tool_call", "tool_result"]
    assert "delta" in event_names
    assert event_names[-2:] == ["final", "done"]


def test_stream_chat_message_api_returns_sse_error_for_missing_session(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/chat/sessions/missing/messages:stream",
        json={"message": "分析 Brand A 2025FW 针织卖什么"},
    )

    assert response.status_code == 200
    events = parse_sse_events(response.text)
    assert events[0][0] == "error"
    assert events[0][1]["code"] == "SESSION_NOT_FOUND"
