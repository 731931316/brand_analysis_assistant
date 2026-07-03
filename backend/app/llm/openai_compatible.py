from collections.abc import Iterable

from fastapi import status

from app.core.errors import AppError, ErrorCode
from app.llm.base import LLMAdapter
from app.schemas.agent import AgentPlan
from app.schemas.memory import MemoryMessage, MemorySnapshot
from app.schemas.tool import ToolDefinition, ToolResult


class OpenAICompatibleAdapter(LLMAdapter):
    def plan(
        self,
        *,
        messages: list[MemoryMessage],
        tools: list[ToolDefinition],
        memory: MemorySnapshot | None = None,
    ) -> AgentPlan:
        del messages, tools, memory
        raise AppError(
            code=ErrorCode.LLM_UNAVAILABLE,
            message="OpenAI Compatible Adapter 尚未启用真实调用",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    def stream_response(
        self,
        *,
        plan: AgentPlan,
        tool_results: list[ToolResult],
    ) -> Iterable[str]:
        del plan, tool_results
        raise AppError(
            code=ErrorCode.LLM_UNAVAILABLE,
            message="OpenAI Compatible Adapter 尚未启用真实流式调用",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
