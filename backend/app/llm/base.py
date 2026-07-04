from abc import ABC, abstractmethod
from collections.abc import Iterable

from app.schemas.agent import AgentPlan
from app.schemas.memory import MemoryMessage, MemorySnapshot
from app.schemas.tool import ToolDefinition, ToolResult


class LLMAdapter(ABC):
    generates_answers: bool = False

    @abstractmethod
    def plan(
        self,
        *,
        messages: list[MemoryMessage],
        tools: list[ToolDefinition],
        memory: MemorySnapshot | None = None,
    ) -> AgentPlan:
        raise NotImplementedError

    @abstractmethod
    def stream_response(
        self,
        *,
        plan: AgentPlan,
        tool_results: list[ToolResult],
    ) -> Iterable[str]:
        raise NotImplementedError
