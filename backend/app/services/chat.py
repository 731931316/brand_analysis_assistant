import json
from collections.abc import Iterator
from typing import Any

from sqlalchemy.orm import Session

from app.agents import BrandAnalysisAgent
from app.api.errors import error_payload
from app.core.config import get_settings
from app.core.errors import AppError, ErrorCode
from app.llm import LLMAdapter, build_llm_adapter
from app.memory import SessionMemory
from app.repositories.chat import ChatRepository
from app.schemas.chat import ChatStreamEvent
from app.tools.product_tools import build_product_tool_registry


class ChatService:
    def __init__(
        self,
        *,
        session: Session,
        llm_adapter: LLMAdapter | None = None,
    ) -> None:
        self.session = session
        self.repository = ChatRepository(session)
        self.memory = SessionMemory(self.repository)
        self.llm_adapter = llm_adapter or build_llm_adapter(get_settings())

    def create_session(self, *, title: str | None = None) -> str:
        session_id = self.memory.create_session(title=title or "新会话")
        self.session.commit()
        return session_id

    def stream_message(
        self,
        *,
        session_id: str,
        user_message: str,
        request_id: str,
    ) -> Iterator[ChatStreamEvent]:
        try:
            snapshot = self.memory.load(session_id)
            self.memory.append_message(session_id=session_id, role="user", content=user_message)
            self.session.flush()

            yield ChatStreamEvent(
                event="meta",
                data={"session_id": session_id, "request_id": request_id},
            )

            agent = BrandAnalysisAgent(
                llm_adapter=self.llm_adapter,
                tool_registry=build_product_tool_registry(self.session),
            )
            result = agent.run_tools(user_message=user_message, memory=snapshot)

            for tool_result in result.tool_results:
                yield ChatStreamEvent(
                    event="tool_call",
                    data={
                        "tool_call_id": tool_result.tool_call_id,
                        "tool_name": tool_result.tool_name,
                        "payload": tool_result.payload,
                    },
                )
                self._persist_tool_result(
                    session_id=session_id,
                    request_id=request_id,
                    tool_result=tool_result.model_dump(mode="json"),
                )
                yield ChatStreamEvent(
                    event="tool_result",
                    data={
                        "tool_call_id": tool_result.tool_call_id,
                        "tool_name": tool_result.tool_name,
                        "status": tool_result.status,
                    },
                )

            if result.tool_results:
                latest_tool_call_id = result.tool_results[-1].tool_call_id
                latest_scope = result.plan.scope.model_dump(mode="json")
                latest_scope["latest_tool_call_id"] = latest_tool_call_id
                self.memory.save_scope(session_id=session_id, latest_scope_json=latest_scope)

            answer_chunks: list[str] = []
            for chunk in agent.stream_answer(plan=result.plan, tool_results=result.tool_results):
                answer_chunks.append(chunk)
                yield ChatStreamEvent(event="delta", data={"text": chunk})

            answer_text = "".join(answer_chunks).strip()

            self.memory.append_message(
                session_id=session_id,
                role="assistant",
                content=answer_text,
            )
            yield ChatStreamEvent(
                event="final",
                data={
                    "action": result.plan.action,
                    "message": answer_text,
                    "tool_count": len(result.tool_results),
                },
            )
            self.session.commit()
            yield ChatStreamEvent(event="done", data={})
        except AppError as exc:
            self.session.rollback()
            yield ChatStreamEvent(
                event="error",
                data=error_payload(
                    code=exc.code,
                    message=exc.message,
                    request_id=request_id,
                    details=exc.details,
                ),
            )
            yield ChatStreamEvent(event="done", data={})
        except Exception:
            self.session.rollback()
            yield ChatStreamEvent(
                event="error",
                data=error_payload(
                    code=ErrorCode.INTERNAL_ERROR,
                    message="服务内部错误",
                    request_id=request_id,
                    details={},
                ),
            )
            yield ChatStreamEvent(event="done", data={})

    def _persist_tool_result(
        self,
        *,
        session_id: str,
        request_id: str,
        tool_result: dict[str, Any],
    ) -> None:
        data = tool_result.get("data") if tool_result.get("status") == "success" else None
        summary = self._tool_result_summary(data)
        self.repository.append_tool_call_log(
            log_id=tool_result["tool_call_id"],
            session_id=session_id,
            request_id=request_id,
            tool_name=tool_result["tool_name"],
            tool_input_json=tool_result["payload"],
            tool_result_summary_json=summary,
            tool_status=tool_result["status"],
            duration_ms=tool_result["duration_ms"],
            error_message=tool_result.get("error_message"),
        )

    @staticmethod
    def _tool_result_summary(data: Any) -> dict[str, Any] | None:
        if not isinstance(data, dict):
            return None
        summary_keys = ("product_count", "analysis_eligible", "total_matches")
        summary = {key: data[key] for key in summary_keys if key in data}
        if "products" in data:
            summary["returned_products"] = len(data["products"])
        return summary


def encode_sse_event(event: ChatStreamEvent) -> str:
    payload = json.dumps(event.data, ensure_ascii=False)
    return f"event: {event.event}\ndata: {payload}\n\n"
