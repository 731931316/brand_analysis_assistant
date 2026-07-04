from app.core.config import Settings
from app.llm import FakeLLMAdapter, OpenAICompatibleAdapter, build_llm_adapter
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


def test_deepseek_adapter_parses_plan_response() -> None:
    settings = Settings(
        llm_provider="deepseek",
        llm_model="deepseek-chat",
        deepseek_api_key="test_key",
    )
    adapter = OpenAICompatibleAdapter(settings=settings)
    adapter._post_chat_completion = lambda payload: {  # type: ignore[method-assign]
        "choices": [
            {
                "message": {
                    "content": (
                        '{"action":"brand_analysis",'
                        '"scope":{"brand_name":"Brand A","category_codes":["knitwear"],'
                        '"season_codes":["2025FW"],"start_date":null,"end_date":null},'
                        '"tool_calls":[{"tool_name":"query_brand_product_summary","payload":{}}],'
                        '"candidate_intent_code":null,"reason":"测试","clarification_question":null}'
                    )
                }
            }
        ]
    }

    plan = adapter.plan(
        messages=[MemoryMessage(role="user", content="分析 Brand A 2025FW 针织卖什么")],
        tools=[],
    )

    assert plan.action == "brand_analysis"
    assert plan.tool_calls[0].payload["brand_name"] == "Brand A"
    assert plan.tool_calls[0].payload["category_codes"] == ["knitwear"]


def test_deepseek_adapter_extracts_json_from_markdown_response() -> None:
    settings = Settings(
        llm_provider="deepseek",
        llm_model="deepseek-chat",
        deepseek_api_key="test_key",
    )
    adapter = OpenAICompatibleAdapter(settings=settings)
    adapter._post_chat_completion = lambda payload: {  # type: ignore[method-assign]
        "choices": [
            {
                "message": {
                    "content": (
                        "好的，查询计划如下：\n"
                        "```json\n"
                        '{"action":"brand_analysis",'
                        '"scope":{"brand_name":"Brand A","category_codes":["knitwear"],'
                        '"season_codes":["2025FW"],"start_date":null,"end_date":null},'
                        '"tool_calls":[{"tool_name":"query_brand_product_summary","payload":{}}],'
                        '"candidate_intent_code":null,"reason":"测试","clarification_question":null}'
                        "\n```"
                    )
                }
            }
        ]
    }

    plan = adapter.plan(
        messages=[MemoryMessage(role="user", content="分析 Brand A 2025FW 针织卖什么")],
        tools=[],
    )

    assert plan.action == "brand_analysis"
    assert plan.scope.brand_name == "Brand A"


def test_deepseek_adapter_accepts_tool_call_name_list() -> None:
    settings = Settings(
        llm_provider="deepseek",
        llm_model="deepseek-chat",
        deepseek_api_key="test_key",
    )
    adapter = OpenAICompatibleAdapter(settings=settings)
    adapter._post_chat_completion = lambda payload: {  # type: ignore[method-assign]
        "choices": [
            {
                "message": {
                    "content": (
                        '{"action":"brand_analysis",'
                        '"scope":{"brand_name":"Brand A","category_codes":["knitwear"],'
                        '"season_codes":["2025FW"],"start_date":null,"end_date":null},'
                        '"tool_calls":["query_brand_product_summary"],'
                        '"candidate_intent_code":null,"reason":"测试","clarification_question":null}'
                    )
                }
            }
        ]
    }

    plan = adapter.plan(
        messages=[MemoryMessage(role="user", content="分析 Brand A 2025FW 针织卖什么")],
        tools=[],
    )

    assert plan.tool_calls[0].tool_name == "query_brand_product_summary"
    assert plan.tool_calls[0].payload["brand_name"] == "Brand A"


def test_deepseek_adapter_accepts_openai_style_tool_call() -> None:
    settings = Settings(
        llm_provider="deepseek",
        llm_model="deepseek-chat",
        deepseek_api_key="test_key",
    )
    adapter = OpenAICompatibleAdapter(settings=settings)
    adapter._post_chat_completion = lambda payload: {  # type: ignore[method-assign]
        "choices": [
            {
                "message": {
                    "content": (
                        '{"action":"brand_analysis",'
                        '"scope":{"brand_name":"Brand B","category_codes":["outerwear"],'
                        '"season_codes":["2025SS"],"start_date":null,"end_date":null},'
                        '"tool_calls":[{"name":"query_brand_product_summary",'
                        '"arguments":{"brand_name":"Brand B",'
                        '"category_codes":["outerwear"],"season_codes":["2025SS"],'
                        '"start_date":null,"end_date":null}}],'
                        '"candidate_intent_code":null,"reason":"测试","clarification_question":null}'
                    )
                }
            }
        ]
    }

    plan = adapter.plan(
        messages=[MemoryMessage(role="user", content="分析 Brand B 2025SS 外套")],
        tools=[],
    )

    assert plan.tool_calls[0].tool_name == "query_brand_product_summary"
    assert plan.tool_calls[0].payload["brand_name"] == "Brand B"
    assert plan.tool_calls[0].payload["category_codes"] == ["outerwear"]
    assert plan.tool_calls[0].payload["season_codes"] == ["2025SS"]


def test_deepseek_adapter_generates_answer_response() -> None:
    settings = Settings(
        llm_provider="deepseek",
        llm_model="deepseek-chat",
        deepseek_api_key="test_key",
    )
    adapter = OpenAICompatibleAdapter(settings=settings)
    adapter._post_chat_completion_stream = lambda payload: iter(  # type: ignore[method-assign]
        ["## 商品结构\n", "基于工具结果回答。\n"]
    )
    plan = FakeLLMAdapter().plan(
        messages=[MemoryMessage(role="user", content="分析 Brand A 2025FW 针织卖什么")],
        tools=[],
    )

    chunks = list(
        adapter.stream_response(
            plan=plan,
            tool_results=[ToolResult(tool_name="query_brand_product_summary", data={})],
        )
    )

    assert "".join(chunks) == "## 商品结构\n基于工具结果回答。\n"


def test_deepseek_adapter_uses_native_stream_payload() -> None:
    settings = Settings(
        llm_provider="deepseek",
        llm_model="deepseek-chat",
        deepseek_api_key="test_key",
    )
    adapter = OpenAICompatibleAdapter(settings=settings)
    captured_payloads: list[dict] = []

    def fake_stream(payload: dict):
        captured_payloads.append(payload)
        yield "分"
        yield "析"

    adapter._post_chat_completion_stream = fake_stream  # type: ignore[method-assign]
    plan = FakeLLMAdapter().plan(
        messages=[MemoryMessage(role="user", content="分析 Brand A 2025FW 针织卖什么")],
        tools=[],
    )

    chunks = list(
        adapter.stream_response(
            plan=plan,
            tool_results=[ToolResult(tool_name="query_brand_product_summary", data={})],
        )
    )

    assert chunks == ["分", "析"]
    assert captured_payloads[0]["stream"] is True


def test_build_llm_adapter_uses_deepseek_provider() -> None:
    settings = Settings(llm_provider="deepseek", deepseek_api_key="test_key")

    adapter = build_llm_adapter(settings)

    assert isinstance(adapter, OpenAICompatibleAdapter)
