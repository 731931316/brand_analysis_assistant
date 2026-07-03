from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import Brand, Product, ProductMaterial, ProductSellingPoint, ProductTag
from app.scripts.seed_demo_data import seed_demo_data


def test_seed_demo_data_is_idempotent() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()
        seed_demo_data(session)
        session.commit()

        assert len(session.scalars(select(Brand)).all()) == 3
        assert len(session.scalars(select(Product)).all()) == 18
        assert len(session.scalars(select(ProductMaterial)).all()) == 34
        assert len(session.scalars(select(ProductTag)).all()) == 36
        assert len(session.scalars(select(ProductSellingPoint)).all()) == 36


def test_seed_products_include_data_version_and_capture_time() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()

        products = session.scalars(select(Product)).all()

    assert all(product.dataset_version == "demo_v1" for product in products)
    assert all(product.data_captured_at is not None for product in products)
