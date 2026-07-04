from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.repositories.products import ProductRepository
from app.schemas.product import ProductSummaryQuery
from app.scripts.seed_demo_data import seed_demo_data
from app.services.product_analysis import ProductAnalysisService


def test_product_analysis_returns_summary_and_top_directions() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()

        service = ProductAnalysisService(ProductRepository(session))
        summary = service.get_summary(
            ProductSummaryQuery(
                brand_name="Brand A",
                category_codes=["knitwear", "dress", "outerwear"],
                season_codes=["2025FW"],
            )
        )

    assert summary.product_count >= 16
    assert summary.analysis_eligible is True
    assert summary.price_statistics.median is not None
    assert summary.top_materials
    assert summary.top_directions
    assert summary.top_directions[0].score > 0
    assert summary.grouped_summaries


def test_product_analysis_no_products_returns_empty_summary() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()

        service = ProductAnalysisService(ProductRepository(session))
        summary = service.get_summary(
            ProductSummaryQuery(
                brand_name="Brand A",
                category_codes=["outerwear"],
                season_codes=["2025SS"],
            )
        )

    assert summary.product_count == 0
    assert summary.analysis_eligible is False
    assert summary.insufficient_data_reason == "当前查询范围内无商品记录"
    assert summary.top_directions == []
