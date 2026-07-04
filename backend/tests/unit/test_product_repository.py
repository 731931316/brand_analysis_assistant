from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.repositories.products import ProductRepository
from app.schemas.product import ProductSummaryQuery
from app.scripts.seed_demo_data import seed_demo_data


def test_product_repository_uses_scope_filters() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()

        repository = ProductRepository(session)
        products = repository.list_products_for_summary(
            ProductSummaryQuery(
                brand_name="Brand A",
                category_codes=["knitwear"],
                season_codes=["2025FW"],
            )
        )

    assert len(products) >= 10
    assert {product.category_code for product in products} == {"knitwear"}
    assert {product.season_code for product in products} == {"2025FW"}


def test_product_repository_supports_date_range() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()

        repository = ProductRepository(session)
        products = repository.list_products_for_summary(
            ProductSummaryQuery(
                brand_name="Brand A",
                category_codes=["knitwear", "outerwear"],
                start_date="2025-08-01",
                end_date="2025-08-31",
            )
        )

    external_ids = {product.external_product_id for product in products}
    assert {"A-KN-FW-001", "A-KN-FW-002"}.issubset(external_ids)
    assert all(product.launch_date is not None for product in products)
    assert all(product.launch_date.month == 8 for product in products)
