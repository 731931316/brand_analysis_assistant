from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.request_context import get_request_id
from app.db.session import get_db_session
from app.schemas.chat import (
    ChatMessageStreamRequest,
    ChatSessionCreateRequest,
    ChatSessionCreateResponse,
)
from app.services.chat import ChatService, encode_sse_event

router = APIRouter(prefix="/chat", tags=["chat"])
DbSession = Annotated[Session, Depends(get_db_session)]


@router.post("/sessions")
async def create_chat_session(
    session: DbSession,
    payload: ChatSessionCreateRequest | None = None,
) -> ChatSessionCreateResponse:
    service = ChatService(session=session)
    session_id = service.create_session(title=payload.title if payload else None)
    return ChatSessionCreateResponse(session_id=session_id)


@router.post("/sessions/{session_id}/messages:stream")
async def stream_chat_message(
    session_id: str,
    payload: ChatMessageStreamRequest,
    request: Request,
    session: DbSession,
) -> StreamingResponse:
    service = ChatService(session=session)
    events = service.stream_message(
        session_id=session_id,
        user_message=payload.message,
        request_id=get_request_id(request),
    )
    return StreamingResponse(
        (encode_sse_event(event) for event in events),
        media_type="text/event-stream",
    )
