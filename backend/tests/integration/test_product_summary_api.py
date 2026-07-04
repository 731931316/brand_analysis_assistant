from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.scripts.seed_demo_data import seed_demo_data


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    with Session(engine) as session:
        seed_demo_data(session)
        session.commit()

    def override_session() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db_session] = override_session

    with TestClient(app) as test_client:
        yield test_client


def test_product_summary_api_returns_success(client: TestClient) -> None:
    response = client.get(
        "/api/v1/products/summary",
        params=[
            ("brand_name", "Brand A"),
            ("category_code", "针织"),
            ("category_code", "连衣裙"),
            ("category_code", "外套"),
            ("season_code", "2025FW"),
        ],
    )

    assert response.status_code == 200
    body = response.json()
    assert body["product_count"] >= 16
    assert body["analysis_eligible"] is True
    assert body["top_directions"]


def test_product_summary_api_returns_brand_not_found(client: TestClient) -> None:
    response = client.get(
        "/api/v1/products/summary",
        params=[("brand_name", "Unknown"), ("category_code", "针织")],
    )

    assert response.status_code == 404
    assert response.json()["code"] == "BRAND_NOT_FOUND"


def test_product_summary_api_returns_empty_summary(client: TestClient) -> None:
    response = client.get(
        "/api/v1/products/summary",
        params=[
            ("brand_name", "Brand A"),
            ("category_code", "outerwear"),
            ("season_code", "2025SS"),
        ],
    )

    assert response.status_code == 200
    body = response.json()
    assert body["product_count"] == 0
    assert body["analysis_eligible"] is False


def test_product_summary_api_rejects_conflicting_time_filters(client: TestClient) -> None:
    response = client.get(
        "/api/v1/products/summary",
        params=[
            ("brand_name", "Brand A"),
            ("category_code", "针织"),
            ("season_code", "2025FW"),
            ("start_date", "2025-01-01"),
            ("end_date", "2025-12-31"),
        ],
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"
