import pytest
from pydantic import BaseModel

from app.core.errors import AppError, ErrorCode
from app.tools.base import BaseTool
from app.tools.registry import ToolRegistry


class EchoInput(BaseModel):
    value: str


class EchoOutput(BaseModel):
    value: str


class EchoTool(BaseTool):
    name = "echo"
    description = "Echo test tool"
    input_model = EchoInput
    output_model = EchoOutput

    def _run(self, validated_input: BaseModel) -> EchoOutput:
        echo_input = EchoInput.model_validate(validated_input)
        return EchoOutput(value=echo_input.value)


def test_tool_registry_registers_and_runs_tool() -> None:
    registry = ToolRegistry()
    registry.register(EchoTool())

    result = registry.run("echo", {"value": "ok"})

    assert result.tool_name == "echo"
    assert result.data == {"value": "ok"}
    assert registry.definitions()[0].name == "echo"


def test_tool_registry_rejects_duplicate_and_unknown_tool() -> None:
    registry = ToolRegistry()
    registry.register(EchoTool())

    with pytest.raises(AppError) as duplicate_error:
        registry.register(EchoTool())
    assert duplicate_error.value.code == ErrorCode.VALIDATION_ERROR

    with pytest.raises(AppError) as unknown_error:
        registry.get("missing")
    assert unknown_error.value.code == ErrorCode.TOOL_EXECUTION_FAILED
