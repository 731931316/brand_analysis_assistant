from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.chat import ChatMessage, ChatSession, ToolCallLog


class ChatRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_session(self, *, session_id: str, title: str) -> ChatSession:
        chat_session = ChatSession(id=session_id, title=title)
        self.session.add(chat_session)
        self.session.flush()
        return chat_session

    def get_session(self, session_id: str) -> ChatSession | None:
        return self.session.get(ChatSession, session_id)

    def update_latest_scope(self, *, session_id: str, latest_scope_json: dict[str, Any]) -> None:
        chat_session = self.session.get(ChatSession, session_id)
        if chat_session is None:
            return
        chat_session.latest_scope_json = latest_scope_json
        self.session.flush()

    def update_running_summary(self, *, session_id: str, running_summary: str) -> None:
        chat_session = self.session.get(ChatSession, session_id)
        if chat_session is None:
            return
        chat_session.running_summary = running_summary
        self.session.flush()

    def append_message(
        self,
        *,
        message_id: str,
        session_id: str,
        role: str,
        content: str,
        tool_name: str | None = None,
        tool_result_summary_json: dict[str, Any] | None = None,
    ) -> ChatMessage:
        message = ChatMessage(
            id=message_id,
            session_id=session_id,
            role=role,
            content=content,
            tool_name=tool_name,
            tool_result_summary_json=tool_result_summary_json,
        )
        self.session.add(message)
        self.session.flush()
        return message

    def list_recent_messages(self, *, session_id: str, limit: int = 8) -> list[ChatMessage]:
        statement = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
            .limit(limit)
        )
        messages = list(self.session.scalars(statement))
        return list(reversed(messages))

    def count_messages(self, session_id: str) -> int:
        statement = select(func.count(ChatMessage.id)).where(ChatMessage.session_id == session_id)
        return int(self.session.scalar(statement) or 0)

    def append_tool_call_log(
        self,
        *,
        log_id: str,
        session_id: str,
        request_id: str,
        tool_name: str,
        tool_input_json: dict[str, Any],
        tool_result_summary_json: dict[str, Any] | None,
        tool_status: str,
        duration_ms: int,
        error_message: str | None = None,
    ) -> ToolCallLog:
        log = ToolCallLog(
            id=log_id,
            session_id=session_id,
            request_id=request_id,
            tool_name=tool_name,
            tool_input_json=tool_input_json,
            tool_result_summary_json=tool_result_summary_json,
            tool_status=tool_status,
            duration_ms=duration_ms,
            error_message=error_message,
        )
        self.session.add(log)
        self.session.flush()
        return log
