from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.repositories.products import ProductRepository
from app.schemas.product import ProductSummaryQuery
from app.scripts.seed_demo_data import seed_demo_data
from app.services.fabric_rules import FabricRecommendationService, load_fabric_rules
from app.services.product_analysis import ProductAnalysisService


def test_fabric_rules_load_expected_rule() -> None:
    rules = load_fabric_rules()

    assert any(rule.rule_id == "knitwear_commuter_pilling_resistant" for rule in rules.rules)


def test_fabric_recommendation_matches_summary_directions() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()
        summary = ProductAnalysisService(ProductRepository(session)).get_summary(
            ProductSummaryQuery(
                brand_name="Brand A",
                category_codes=["knitwear", "dress", "outerwear"],
                season_codes=["2025FW"],
            )
        )

    recommendations = FabricRecommendationService().recommend(summary)

    assert recommendations
    assert recommendations[0].fabric_direction
