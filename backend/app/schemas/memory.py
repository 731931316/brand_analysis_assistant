from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

MessageRole = Literal["user", "assistant", "tool", "system"]


class MemoryMessage(BaseModel):
    role: MessageRole
    content: str
    tool_name: str | None = None
    tool_result_summary_json: dict[str, Any] | None = None
    created_at: datetime | None = None


class MemorySnapshot(BaseModel):
    session_id: str
    latest_scope_json: dict[str, Any] | None = None
    recent_messages: list[MemoryMessage] = Field(default_factory=list)
    running_summary: str | None = None
