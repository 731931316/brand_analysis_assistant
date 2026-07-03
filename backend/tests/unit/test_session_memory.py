import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.errors import AppError, ErrorCode
from app.db.base import Base
from app.memory import SessionMemory
from app.repositories.chat import ChatRepository


@pytest.fixture
def db_session() -> Session:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_session_memory_saves_scope_and_returns_recent_eight_messages(db_session: Session) -> None:
    memory = SessionMemory(ChatRepository(db_session))
    session_id = memory.create_session(session_id="session_a", title="Brand A")

    memory.save_scope(
        session_id=session_id,
        latest_scope_json={
            "brand_name": "Brand A",
            "category_codes": ["knitwear"],
            "season_codes": ["2025FW"],
            "start_date": None,
            "end_date": None,
            "latest_tool_call_id": "tool_001",
        },
    )
    for index in range(10):
        memory.append_message(session_id=session_id, role="user", content=f"message {index}")
    db_session.commit()

    snapshot = memory.load(session_id)

    assert snapshot.latest_scope_json == {
        "brand_name": "Brand A",
        "category_codes": ["knitwear"],
        "season_codes": ["2025FW"],
        "start_date": None,
        "end_date": None,
        "latest_tool_call_id": "tool_001",
    }
    assert [message.content for message in snapshot.recent_messages] == [
        "message 2",
        "message 3",
        "message 4",
        "message 5",
        "message 6",
        "message 7",
        "message 8",
        "message 9",
    ]
    assert snapshot.running_summary == "会话已累计 10 条消息；最近问题：message 9"


def test_session_memory_isolated_by_session(db_session: Session) -> None:
    memory = SessionMemory(ChatRepository(db_session))
    memory.create_session(session_id="session_a", title="A")
    memory.create_session(session_id="session_b", title="B")
    memory.append_message(session_id="session_a", role="user", content="A only")
    memory.append_message(session_id="session_b", role="user", content="B only")
    db_session.commit()

    snapshot_a = memory.load("session_a")
    snapshot_b = memory.load("session_b")

    assert [message.content for message in snapshot_a.recent_messages] == ["A only"]
    assert [message.content for message in snapshot_b.recent_messages] == ["B only"]


def test_session_memory_rejects_unknown_session(db_session: Session) -> None:
    memory = SessionMemory(ChatRepository(db_session))

    with pytest.raises(AppError) as error:
        memory.load("missing")

    assert error.value.code == ErrorCode.SESSION_NOT_FOUND
