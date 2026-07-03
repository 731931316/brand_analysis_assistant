from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.errors import AppError, ErrorCode
from app.db.session import get_db_session
from app.domain.catalog import load_catalog_normalizer
from app.repositories.products import ProductRepository
from app.schemas.product import ProductSummaryQuery, ProductSummaryResponse
from app.services.product_analysis import ProductAnalysisService

router = APIRouter(prefix="/products", tags=["products"])
DbSession = Annotated[Session, Depends(get_db_session)]


@router.get("/summary")
async def product_summary(
    brand_name: Annotated[str, Query(min_length=1)],
    category_code: Annotated[list[str], Query(min_length=1)],
    session: DbSession,
    season_code: Annotated[list[str] | None, Query()] = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> ProductSummaryResponse:
    normalizer = load_catalog_normalizer()
    brand = normalizer.normalize_brand(brand_name)
    category_codes = normalizer.normalize_category_codes(category_code)
    season_codes = normalizer.normalize_season_codes(season_code or [])

    try:
        query = ProductSummaryQuery(
            brand_name=brand.display_name,
            category_codes=category_codes,
            season_codes=season_codes,
            start_date=start_date,
            end_date=end_date,
        )
    except ValidationError as exc:
        raise AppError(
            code=ErrorCode.VALIDATION_ERROR,
            message="请求参数不合法",
            status_code=422,
            details={"error": str(exc)},
        ) from exc

    service = ProductAnalysisService(ProductRepository(session))
    return service.get_summary(query)
