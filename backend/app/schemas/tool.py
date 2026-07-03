from typing import Any

from pydantic import BaseModel, Field


class ToolInput(BaseModel):
    payload: dict[str, Any]


class ToolResult(BaseModel):
    tool_name: str
    status: str = "success"
    data: dict[str, Any]


class ToolDefinition(BaseModel):
    name: str
    description: str
    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)
