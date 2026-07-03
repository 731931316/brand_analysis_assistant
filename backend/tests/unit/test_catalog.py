import pytest

from app.core.errors import AppError, ErrorCode
from app.domain.catalog import load_catalog_normalizer


def test_catalog_normalizes_brand_category_and_season_aliases() -> None:
    normalizer = load_catalog_normalizer()

    assert normalizer.normalize_brand("BrandA").code == "brand_a"
    assert normalizer.normalize_category_codes(["针织", "毛衫"]) == ["knitwear"]
    assert normalizer.normalize_season_codes(["2025秋冬", "25FW"]) == ["2025FW"]


def test_catalog_rejects_unknown_category() -> None:
    normalizer = load_catalog_normalizer()

    with pytest.raises(AppError) as error:
        normalizer.normalize_category_codes(["不存在的品类"])

    assert error.value.code == ErrorCode.VALIDATION_ERROR
