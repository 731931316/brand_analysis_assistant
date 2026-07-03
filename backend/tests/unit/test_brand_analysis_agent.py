from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.agents import BrandAnalysisAgent
from app.db.base import Base
from app.llm import FakeLLMAdapter
from app.schemas.memory import MemorySnapshot
from app.scripts.seed_demo_data import seed_demo_data
from app.tools.product_tools import build_product_tool_registry
from app.tools.registry import ToolRegistry


def test_brand_analysis_agent_calls_summary_tool_and_formats_answer() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()
        agent = BrandAnalysisAgent(
            llm_adapter=FakeLLMAdapter(),
            tool_registry=build_product_tool_registry(session),
        )

        result = agent.run(
            user_message="分析 Brand A 2025FW 针织卖什么",
            memory=MemorySnapshot(session_id="session_test"),
        )

    assert result.plan.action == "brand_analysis"
    assert result.tool_results[0].tool_name == "query_brand_product_summary"
    assert result.tool_results[0].status == "success"
    assert "## 商品结构" in result.answer_text
    assert "## 品牌主推方向" in result.answer_text


def test_brand_analysis_agent_reuses_scope_for_candidate_search() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()
        agent = BrandAnalysisAgent(
            llm_adapter=FakeLLMAdapter(),
            tool_registry=build_product_tool_registry(session),
        )

        result = agent.run(
            user_message="哪些适合抗起球升级",
            memory=MemorySnapshot(
                session_id="session_test",
                latest_scope_json={
                    "brand_name": "Brand A",
                    "category_codes": ["knitwear"],
                    "season_codes": ["2025FW"],
                },
            ),
        )

    assert result.plan.action == "candidate_product_search"
    assert result.tool_results[0].tool_name == "search_candidate_products"
    assert result.tool_results[0].data["total_matches"] > 0


def test_brand_analysis_agent_clarifies_low_confidence_scope() -> None:
    agent = BrandAnalysisAgent(llm_adapter=FakeLLMAdapter(), tool_registry=ToolRegistry())

    result = agent.run(
        user_message="哪些适合抗起球升级",
        memory=MemorySnapshot(session_id="session_test"),
    )

    assert result.plan.action == "clarify"
    assert result.tool_results == []
    assert "请补充" in result.answer_text
