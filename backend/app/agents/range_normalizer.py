from datetime import date

from pydantic import ValidationError

from app.core.errors import AppError, ErrorCode
from app.domain.catalog import load_catalog_normalizer
from app.schemas.agent import AgentScope


class QueryRangeNormalizer:
    def normalize(
        self,
        *,
        brand_name: str,
        category_texts: list[str],
        season_texts: list[str] | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> AgentScope:
        normalizer = load_catalog_normalizer()
        brand = normalizer.normalize_brand(brand_name)
        category_codes = normalizer.normalize_category_codes(category_texts)
        season_codes = normalizer.normalize_season_codes(season_texts or [])

        try:
            return AgentScope(
                brand_name=brand.display_name,
                category_codes=category_codes,
                season_codes=season_codes,
                start_date=start_date,
                end_date=end_date,
            )
        except ValidationError as exc:
            raise AppError(
                code=ErrorCode.VALIDATION_ERROR,
                message="查询范围不合法",
                status_code=422,
                details={"error": str(exc)},
            ) from exc
