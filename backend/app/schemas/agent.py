from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.domain.catalog import load_catalog_normalizer

AgentAction = Literal["brand_analysis", "candidate_product_search", "clarify"]
AllowedToolName = Literal["query_brand_product_summary", "search_candidate_products"]


class AgentScope(BaseModel):
    brand_name: str | None = None
    category_codes: list[str] = Field(default_factory=list, max_length=5)
    season_codes: list[str] = Field(default_factory=list, max_length=4)
    start_date: date | None = None
    end_date: date | None = None
    latest_tool_call_id: str | None = None

    @field_validator("category_codes")
    @classmethod
    def validate_category_codes(cls, values: list[str]) -> list[str]:
        normalizer = load_catalog_normalizer()
        invalid_codes = [code for code in values if not normalizer.is_category_code(code)]
        if invalid_codes:
            raise ValueError(f"未知 category_code: {', '.join(invalid_codes)}")
        return values

    @field_validator("season_codes")
    @classmethod
    def validate_season_codes(cls, values: list[str]) -> list[str]:
        normalizer = load_catalog_normalizer()
        invalid_codes = [code for code in values if not normalizer.is_season_code(code)]
        if invalid_codes:
            raise ValueError(f"未知 season_code: {', '.join(invalid_codes)}")
        return values

    @model_validator(mode="after")
    def validate_time_range(self) -> "AgentScope":
        has_dates = self.start_date is not None or self.end_date is not None
        if self.season_codes and has_dates:
            raise ValueError("season_codes 与 start_date/end_date 只能二选一")
        if has_dates and (self.start_date is None or self.end_date is None):
            raise ValueError("使用日期范围时 start_date 和 end_date 必须同时提供")
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date 不能晚于 end_date")
        return self


class ToolCallRequest(BaseModel):
    tool_name: AllowedToolName
    payload: dict[str, Any] = Field(default_factory=dict)


class AgentPlan(BaseModel):
    action: AgentAction
    scope: AgentScope = Field(default_factory=AgentScope)
    tool_calls: list[ToolCallRequest] = Field(default_factory=list)
    candidate_intent_code: str | None = None
    reason: str
    clarification_question: str | None = None

    @model_validator(mode="after")
    def validate_action_contract(self) -> "AgentPlan":
        if self.action == "candidate_product_search" and not self.candidate_intent_code:
            raise ValueError("candidate_product_search 需要 candidate_intent_code")
        if self.action == "clarify" and self.tool_calls:
            raise ValueError("clarify 不应包含 Tool 调用")
        return self


class AgentToolResult(BaseModel):
    tool_call_id: str
    tool_name: AllowedToolName
    payload: dict[str, Any]
    status: str
    data: dict[str, Any] | None = None
    error_message: str | None = None
    duration_ms: int = 0


class AgentRunResult(BaseModel):
    plan: AgentPlan
    tool_results: list[AgentToolResult] = Field(default_factory=list)
    answer_text: str
