from datetime import date

import pytest

from app.agents import QueryRangeNormalizer
from app.core.errors import AppError, ErrorCode


def test_range_normalizer_maps_aliases_to_codes() -> None:
    normalizer = QueryRangeNormalizer()

    scope = normalizer.normalize(
        brand_name="BrandA",
        category_texts=["针织", "外套"],
        season_texts=["25FW"],
    )

    assert scope.brand_name == "Brand A"
    assert scope.category_codes == ["knitwear", "outerwear"]
    assert scope.season_codes == ["2025FW"]


def test_range_normalizer_rejects_unknown_brand_or_category() -> None:
    normalizer = QueryRangeNormalizer()

    with pytest.raises(AppError) as brand_error:
        normalizer.normalize(brand_name="Unknown", category_texts=["针织"])

    with pytest.raises(AppError) as category_error:
        normalizer.normalize(brand_name="Brand A", category_texts=["不存在"])

    assert brand_error.value.code == ErrorCode.BRAND_NOT_FOUND
    assert category_error.value.code == ErrorCode.VALIDATION_ERROR


def test_range_normalizer_rejects_conflicting_time_filters() -> None:
    normalizer = QueryRangeNormalizer()

    with pytest.raises(AppError) as error:
        normalizer.normalize(
            brand_name="Brand A",
            category_texts=["针织"],
            season_texts=["2025FW"],
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
        )

    assert error.value.code == ErrorCode.VALIDATION_ERROR


def test_range_normalizer_rejects_overwide_categories() -> None:
    normalizer = QueryRangeNormalizer()

    with pytest.raises(AppError) as error:
        normalizer.normalize(
            brand_name="Brand A",
            category_texts=["针织", "外套", "连衣裙", "针织", "外套", "连衣裙"],
        )

    assert error.value.code == ErrorCode.VALIDATION_ERROR
