from typing import Any, Literal

from pydantic import BaseModel, Field

ChatStreamEventType = Literal[
    "meta",
    "tool_call",
    "tool_result",
    "delta",
    "final",
    "error",
    "done",
]


class ChatSessionCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class ChatSessionCreateResponse(BaseModel):
    session_id: str


class ChatMessageStreamRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatStreamEvent(BaseModel):
    event: ChatStreamEventType
    data: dict[str, Any] = Field(default_factory=dict)
