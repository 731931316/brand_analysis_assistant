from __future__ import annotations

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.repositories.products import ProductRepository
from app.schemas.product import (
    CandidateProductQuery,
    CandidateProductsResponse,
    ProductSummaryQuery,
    ProductSummaryResponse,
)
from app.services.candidate_rules import CandidateConditionService
from app.services.product_analysis import ProductAnalysisService
from app.tools.base import BaseTool
from app.tools.registry import ToolRegistry


class ProductSummaryToolInput(ProductSummaryQuery):
    pass


class CandidateProductsToolInput(ProductSummaryQuery):
    intent_code: str
    limit: int = Field(default=10, ge=1, le=50)


class ProductSummaryTool(BaseTool):
    name = "query_brand_product_summary"
    description = "查询品牌商品结构、主推方向和面料建议候选。"
    input_model = ProductSummaryToolInput
    output_model = ProductSummaryResponse

    def __init__(self, session: Session) -> None:
        self.service = ProductAnalysisService(ProductRepository(session))

    def _run(self, validated_input: BaseModel) -> ProductSummaryResponse:
        query = ProductSummaryQuery.model_validate(validated_input.model_dump())
        return self.service.get_summary(query)


class CandidateProductsTool(BaseTool):
    name = "search_candidate_products"
    description = "根据规则生成的候选条件筛选具体商品。"
    input_model = CandidateProductsToolInput
    output_model = CandidateProductsResponse

    def __init__(self, session: Session) -> None:
        self.service = ProductAnalysisService(ProductRepository(session))
        self.condition_service = CandidateConditionService()

    def _run(self, validated_input: BaseModel) -> CandidateProductsResponse:
        input_data = CandidateProductsToolInput.model_validate(validated_input)
        candidate_condition = self.condition_service.get_condition(input_data.intent_code)
        query = CandidateProductQuery(
            brand_name=input_data.brand_name,
            category_codes=input_data.category_codes,
            season_codes=input_data.season_codes,
            start_date=input_data.start_date,
            end_date=input_data.end_date,
            candidate_condition=candidate_condition,
            limit=input_data.limit,
        )
        return self.service.search_candidates(query)


def build_product_tool_registry(session: Session) -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(ProductSummaryTool(session))
    registry.register(CandidateProductsTool(session))
    return registry
