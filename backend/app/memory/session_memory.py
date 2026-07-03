from typing import Any
from uuid import uuid4

from fastapi import status

from app.core.errors import AppError, ErrorCode
from app.repositories.chat import ChatRepository
from app.schemas.memory import MemoryMessage, MemorySnapshot, MessageRole


class SessionMemory:
    def __init__(self, repository: ChatRepository) -> None:
        self.repository = repository

    def create_session(self, *, session_id: str | None = None, title: str = "新会话") -> str:
        new_session_id = session_id or f"session_{uuid4().hex}"
        self.repository.create_session(session_id=new_session_id, title=title)
        return new_session_id

    def load(self, session_id: str) -> MemorySnapshot:
        chat_session = self.repository.get_session(session_id)
        if chat_session is None:
            raise AppError(
                code=ErrorCode.SESSION_NOT_FOUND,
                message="会话不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                details={"session_id": session_id},
            )
        messages = [
            MemoryMessage(
                role=message.role,
                content=message.content,
                tool_name=message.tool_name,
                tool_result_summary_json=message.tool_result_summary_json,
                created_at=message.created_at,
            )
            for message in self.repository.list_recent_messages(session_id=session_id, limit=8)
        ]
        return MemorySnapshot(
            session_id=session_id,
            latest_scope_json=chat_session.latest_scope_json,
            recent_messages=messages,
            running_summary=chat_session.running_summary,
        )

    def save_scope(self, *, session_id: str, latest_scope_json: dict[str, Any]) -> None:
        self._ensure_session(session_id)
        self.repository.update_latest_scope(
            session_id=session_id,
            latest_scope_json=latest_scope_json,
        )

    def append_message(
        self,
        *,
        session_id: str,
        role: MessageRole,
        content: str,
        tool_name: str | None = None,
        tool_result_summary_json: dict[str, Any] | None = None,
    ) -> str:
        self._ensure_session(session_id)
        message_id = f"msg_{uuid4().hex}"
        self.repository.append_message(
            message_id=message_id,
            session_id=session_id,
            role=role,
            content=content,
            tool_name=tool_name,
            tool_result_summary_json=tool_result_summary_json,
        )
        self.update_summary_if_needed(session_id)
        return message_id

    def update_summary_if_needed(self, session_id: str) -> None:
        self._ensure_session(session_id)
        message_count = self.repository.count_messages(session_id)
        if message_count <= 8:
            return
        recent_messages = self.repository.list_recent_messages(session_id=session_id, limit=8)
        latest_content = recent_messages[-1].content if recent_messages else ""
        summary = f"会话已累计 {message_count} 条消息；最近问题：{latest_content}"
        self.repository.update_running_summary(session_id=session_id, running_summary=summary)

    def _ensure_session(self, session_id: str) -> None:
        if self.repository.get_session(session_id) is None:
            raise AppError(
                code=ErrorCode.SESSION_NOT_FOUND,
                message="会话不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                details={"session_id": session_id},
            )
