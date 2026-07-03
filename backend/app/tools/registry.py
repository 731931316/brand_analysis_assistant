from app.core.errors import AppError, ErrorCode
from app.schemas.tool import ToolDefinition, ToolResult
from app.tools.base import BaseTool


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        if tool.name in self._tools:
            raise AppError(
                code=ErrorCode.VALIDATION_ERROR,
                message="Tool 重复注册",
                status_code=422,
                details={"tool_name": tool.name},
            )
        self._tools[tool.name] = tool

    def get(self, tool_name: str) -> BaseTool:
        tool = self._tools.get(tool_name)
        if tool is None:
            raise AppError(
                code=ErrorCode.TOOL_EXECUTION_FAILED,
                message="未知 Tool",
                status_code=500,
                details={"tool_name": tool_name},
            )
        return tool

    def run(self, tool_name: str, payload: dict) -> ToolResult:
        return self.get(tool_name).run(payload)

    def definitions(self) -> list[ToolDefinition]:
        return [tool.definition() for tool in self._tools.values()]
