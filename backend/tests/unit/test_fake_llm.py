import pytest

from app.core.errors import AppError, ErrorCode
from app.llm import FakeLLMAdapter, OpenAICompatibleAdapter
from app.schemas.memory import MemoryMessage, MemorySnapshot
from app.schemas.tool import ToolResult


def test_fake_llm_creates_brand_analysis_plan_without_api_key() -> None:
    adapter = FakeLLMAdapter()

    plan = adapter.plan(
        messages=[MemoryMessage(role="user", content="分析 Brand A 2025FW 针织卖什么")],
        tools=[],
    )

    assert plan.action == "brand_analysis"
    assert plan.scope.brand_name == "Brand A"
    assert plan.scope.category_codes == ["knitwear"]
    assert plan.scope.season_codes == ["2025FW"]
    assert plan.tool_calls[0].tool_name == "query_brand_product_summary"


def test_fake_llm_reuses_memory_scope_for_candidate_search() -> None:
    adapter = FakeLLMAdapter()
    memory = MemorySnapshot(
        session_id="session_test",
        latest_scope_json={
            "brand_name": "Brand A",
            "category_codes": ["knitwear"],
            "season_codes": ["2025FW"],
        },
    )

    plan = adapter.plan(
        messages=[MemoryMessage(role="user", content="哪些适合做抗起球升级")],
        tools=[],
        memory=memory,
    )

    assert plan.action == "candidate_product_search"
    assert plan.candidate_intent_code == "anti_pilling_upgrade"
    assert plan.tool_calls[0].tool_name == "search_candidate_products"
    assert plan.tool_calls[0].payload["intent_code"] == "anti_pilling_upgrade"


def test_fake_llm_clarifies_when_scope_is_incomplete() -> None:
    adapter = FakeLLMAdapter()

    plan = adapter.plan(
        messages=[MemoryMessage(role="user", content="哪些适合做抗起球升级")],
        tools=[],
    )

    assert plan.action == "clarify"
    assert plan.tool_calls == []
    assert plan.clarification_question is not None


def test_fake_llm_stream_is_deterministic() -> None:
    adapter = FakeLLMAdapter()
    plan = adapter.plan(
        messages=[MemoryMessage(role="user", content="分析 Brand A 2025FW 针织卖什么")],
        tools=[],
    )

    tokens = list(
        adapter.stream_response(
            plan=plan,
            tool_results=[ToolResult(tool_name="query_brand_product_summary", data={})],
        )
    )

    assert tokens == ["action=brand_analysis", "; tools=1", "; fake_response_complete"]


def test_openai_compatible_adapter_is_interface_skeleton() -> None:
    adapter = OpenAICompatibleAdapter()

    with pytest.raises(AppError) as error:
        adapter.plan(messages=[], tools=[])

    assert error.value.code == ErrorCode.LLM_UNAVAILABLE
