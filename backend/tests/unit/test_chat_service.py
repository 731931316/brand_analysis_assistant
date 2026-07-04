from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import ChatMessage, ToolCallLog
from app.llm import FakeLLMAdapter
from app.schemas.chat import ChatStreamEvent
from app.scripts.seed_demo_data import seed_demo_data
from app.services.chat import ChatService, encode_sse_event


def test_chat_service_streams_events_and_persists_messages_and_tool_log() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_demo_data(session)
        service = ChatService(session=session, llm_adapter=FakeLLMAdapter())
        session_id = service.create_session(title="测试")

        events = list(
            service.stream_message(
                session_id=session_id,
                user_message="分析 Brand A 2025FW 针织卖什么",
                request_id="req_test",
            )
        )

        messages = list(
            session.scalars(select(ChatMessage).where(ChatMessage.session_id == session_id))
        )
        tool_logs = list(
            session.scalars(select(ToolCallLog).where(ToolCallLog.session_id == session_id))
        )

    assert [event.event for event in events][:3] == ["meta", "tool_call", "tool_result"]
    assert events[-2].event == "final"
    assert events[-1].event == "done"
    assert [message.role for message in messages] == ["user", "assistant"]
    assert tool_logs[0].tool_name == "query_brand_product_summary"
    assert tool_logs[0].tool_status == "success"


def test_chat_service_streams_error_for_missing_session() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        service = ChatService(session=session)
        events = list(
            service.stream_message(
                session_id="missing",
                user_message="分析 Brand A",
                request_id="req_missing",
            )
        )

    assert events[0].event == "error"
    assert events[0].data["code"] == "SESSION_NOT_FOUND"
    assert events[-1].event == "done"


def test_encode_sse_event_uses_event_stream_format() -> None:
    encoded = encode_sse_event(ChatStreamEvent(event="delta", data={"text": "hello"}))

    assert encoded == 'event: delta\ndata: {"text": "hello"}\n\n'
