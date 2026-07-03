from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel

from app.schemas.tool import ToolDefinition, ToolResult


class BaseTool(ABC):
    name: str
    description: str
    input_model: type[BaseModel]
    output_model: type[BaseModel]

    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name=self.name,
            description=self.description,
            input_schema=self.input_model.model_json_schema(),
            output_schema=self.output_model.model_json_schema(),
        )

    def run(self, payload: dict[str, Any]) -> ToolResult:
        validated_input = self.input_model.model_validate(payload)
        output = self._run(validated_input)
        return ToolResult(
            tool_name=self.name,
            data=output.model_dump(mode="json"),
        )

    @abstractmethod
    def _run(self, validated_input: BaseModel) -> BaseModel:
        raise NotImplementedError
