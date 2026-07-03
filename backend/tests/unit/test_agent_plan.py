import pytest
from pydantic import ValidationError

from app.schemas.agent import AgentPlan, AgentScope, ToolCallRequest


def test_agent_plan_accepts_locked_actions_and_tools() -> None:
    plan = AgentPlan(
        action="brand_analysis",
        scope=AgentScope(
            brand_name="Brand A",
            category_codes=["knitwear"],
            season_codes=["2025FW"],
        ),
        reason="分析品牌商品结构。",
        tool_calls=[
            ToolCallRequest(
                tool_name="query_brand_product_summary",
                payload={"brand_name": "Brand A"},
            )
        ],
    )

    assert plan.action == "brand_analysis"
    assert plan.tool_calls[0].tool_name == "query_brand_product_summary"


def test_agent_plan_rejects_invalid_action_and_tool() -> None:
    with pytest.raises(ValidationError):
        AgentPlan(action="free_sql", reason="不允许", tool_calls=[])

    with pytest.raises(ValidationError):
        ToolCallRequest(tool_name="sql_tool", payload={})


def test_agent_plan_rejects_invented_codes() -> None:
    with pytest.raises(ValidationError):
        AgentScope(category_codes=["invented_category"])

    with pytest.raises(ValidationError):
        AgentScope(season_codes=["invented_season"])


def test_candidate_plan_requires_intent_code_and_clarify_has_no_tools() -> None:
    with pytest.raises(ValidationError):
        AgentPlan(action="candidate_product_search", reason="缺少候选意图")

    with pytest.raises(ValidationError):
        AgentPlan(
            action="clarify",
            reason="需要追问",
            tool_calls=[ToolCallRequest(tool_name="query_brand_product_summary", payload={})],
        )
