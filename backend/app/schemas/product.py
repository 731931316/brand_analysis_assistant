from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator


class ProductSummaryQuery(BaseModel):
    brand_name: str
    category_codes: list[str] = Field(min_length=1, max_length=5)
    season_codes: list[str] = Field(default_factory=list, max_length=4)
    start_date: date | None = None
    end_date: date | None = None

    @model_validator(mode="after")
    def validate_time_range(self) -> "ProductSummaryQuery":
        has_dates = self.start_date is not None or self.end_date is not None
        if self.season_codes and has_dates:
            raise ValueError("season_codes 与 start_date/end_date 只能二选一")
        if has_dates and (self.start_date is None or self.end_date is None):
            raise ValueError("使用日期范围时 start_date 和 end_date 必须同时提供")
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date 不能晚于 end_date")
        return self


class QueryScope(BaseModel):
    brand_name: str
    category_codes: list[str]
    season_codes: list[str] = Field(default_factory=list)
    start_date: date | None = None
    end_date: date | None = None


class PriceStatistics(BaseModel):
    min: float | None = None
    median: float | None = None
    max: float | None = None
    average: float | None = None


class RankedItem(BaseModel):
    code: str | None = None
    name: str
    product_count: int


class DirectionSummary(BaseModel):
    direction_code: str
    direction_name: str
    score: float
    tag_product_count: int
    selling_point_product_count: int
    mid_high_price_product_count: int
    sample_products: list[str]


class GroupedSummary(BaseModel):
    category_code: str
    season_code: str | None = None
    product_count: int


class SampleProduct(BaseModel):
    id: int
    product_name: str
    category_code: str
    season_code: str | None = None
    price_amount: Decimal | None = None
    color: str | None = None
    data_captured_at: datetime
    dataset_version: str


class ProductSummaryResponse(BaseModel):
    query_scope: QueryScope
    product_count: int
    analysis_eligible: bool
    insufficient_data_reason: str | None
    price_statistics: PriceStatistics
    top_materials: list[RankedItem]
    top_colors: list[RankedItem]
    top_tags: list[RankedItem]
    top_selling_points: list[RankedItem]
    top_directions: list[DirectionSummary]
    grouped_summaries: list[GroupedSummary]
    sample_products: list[SampleProduct]
