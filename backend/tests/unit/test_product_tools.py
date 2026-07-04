from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.scripts.seed_demo_data import seed_demo_data
from app.tools.product_tools import build_product_tool_registry


def test_product_summary_tool_returns_structured_summary() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()
        registry = build_product_tool_registry(session)
        result = registry.run(
            "query_brand_product_summary",
            {
                "brand_name": "Brand A",
                "category_codes": ["knitwear", "dress", "outerwear"],
                "season_codes": ["2025FW"],
            },
        )

    assert result.status == "success"
    assert result.data["product_count"] >= 16
    assert result.data["fabric_recommendations"]


def test_candidate_products_tool_uses_rule_generated_condition() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()
        registry = build_product_tool_registry(session)
        result = registry.run(
            "search_candidate_products",
            {
                "brand_name": "Brand A",
                "category_codes": ["knitwear", "dress", "outerwear"],
                "season_codes": ["2025FW"],
                "intent_code": "anti_pilling_upgrade",
                "limit": 5,
            },
        )

    assert result.data["total_matches"] > 0
    assert result.data["products"][0]["match_reasons"]
