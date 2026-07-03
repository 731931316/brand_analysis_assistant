from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel

from app.core.config import PROJECT_ROOT
from app.core.errors import AppError, ErrorCode

CATALOG_PATH = PROJECT_ROOT / "backend" / "app" / "domain" / "catalog_taxonomy.yaml"


class CatalogEntry(BaseModel):
    code: str
    display_name: str
    aliases: list[str]


class CatalogTaxonomy(BaseModel):
    brands: list[CatalogEntry]
    categories: list[CatalogEntry]
    seasons: list[CatalogEntry]


class CatalogNormalizer:
    def __init__(self, taxonomy: CatalogTaxonomy) -> None:
        self.taxonomy = taxonomy
        self._brand_aliases = self._build_alias_map(taxonomy.brands)
        self._category_aliases = self._build_alias_map(taxonomy.categories)
        self._season_aliases = self._build_alias_map(taxonomy.seasons)
        self._brands_by_code = {entry.code: entry for entry in taxonomy.brands}
        self._categories_by_code = {entry.code: entry for entry in taxonomy.categories}
        self._seasons_by_code = {entry.code: entry for entry in taxonomy.seasons}

    @staticmethod
    def _normalize_alias(value: str) -> str:
        return value.strip().casefold().replace(" ", "")

    def _build_alias_map(self, entries: list[CatalogEntry]) -> dict[str, CatalogEntry]:
        alias_map: dict[str, CatalogEntry] = {}
        for entry in entries:
            alias_map[self._normalize_alias(entry.code)] = entry
            alias_map[self._normalize_alias(entry.display_name)] = entry
            for alias in entry.aliases:
                alias_map[self._normalize_alias(alias)] = entry
        return alias_map

    def normalize_brand(self, value: str) -> CatalogEntry:
        entry = self._brand_aliases.get(self._normalize_alias(value))
        if entry is None:
            raise AppError(
                code=ErrorCode.BRAND_NOT_FOUND,
                message="未找到匹配的品牌",
                status_code=404,
                details={"brand_name": value},
            )
        return entry

    def normalize_category_codes(self, values: list[str]) -> list[str]:
        if not values:
            raise AppError(
                code=ErrorCode.VALIDATION_ERROR,
                message="category_code 不能为空",
                status_code=422,
                details={"field": "category_code"},
            )
        if len(values) > 5:
            raise AppError(
                code=ErrorCode.VALIDATION_ERROR,
                message="category_code 最多支持 5 个",
                status_code=422,
                details={"field": "category_code", "max": 5},
            )
        return self._normalize_codes(values, self._category_aliases, "category_code")

    def normalize_season_codes(self, values: list[str]) -> list[str]:
        if len(values) > 4:
            raise AppError(
                code=ErrorCode.VALIDATION_ERROR,
                message="season_code 最多支持 4 个",
                status_code=422,
                details={"field": "season_code", "max": 4},
            )
        return self._normalize_codes(values, self._season_aliases, "season_code")

    def _normalize_codes(
        self,
        values: list[str],
        alias_map: dict[str, CatalogEntry],
        field_name: str,
    ) -> list[str]:
        codes: list[str] = []
        for value in values:
            entry = alias_map.get(self._normalize_alias(value))
            if entry is None:
                raise AppError(
                    code=ErrorCode.VALIDATION_ERROR,
                    message=f"无法识别 {field_name}",
                    status_code=422,
                    details={"field": field_name, "value": value},
                )
            if entry.code not in codes:
                codes.append(entry.code)
        return codes

    def category_display_name(self, code: str) -> str:
        return self._categories_by_code[code].display_name

    def season_display_name(self, code: str) -> str:
        return self._seasons_by_code[code].display_name

    def is_category_code(self, code: str) -> bool:
        return code in self._categories_by_code

    def is_season_code(self, code: str) -> bool:
        return code in self._seasons_by_code


@lru_cache
def load_catalog_normalizer(path: Path = CATALOG_PATH) -> CatalogNormalizer:
    with path.open(encoding="utf-8") as file:
        payload = yaml.safe_load(file)
    return CatalogNormalizer(CatalogTaxonomy.model_validate(payload))
