from collections import Counter
from decimal import Decimal
from statistics import median

from app.core.errors import AppError, ErrorCode
from app.db.models import Product
from app.repositories.products import ProductRepository
from app.schemas.product import (
    DirectionSummary,
    GroupedSummary,
    PriceStatistics,
    ProductSummaryQuery,
    ProductSummaryResponse,
    QueryScope,
    RankedItem,
    SampleProduct,
)
from app.services.direction_rules import DirectionDefinition, load_direction_definitions


class ProductAnalysisService:
    def __init__(self, repository: ProductRepository) -> None:
        self.repository = repository

    def get_summary(self, query: ProductSummaryQuery) -> ProductSummaryResponse:
        brand = self.repository.get_brand_by_name(query.brand_name)
        if brand is None:
            raise AppError(
                code=ErrorCode.BRAND_NOT_FOUND,
                message="未找到匹配的品牌",
                status_code=404,
                details={"brand_name": query.brand_name},
            )

        products = self.repository.list_products_for_summary(query)
        product_count = len(products)
        analysis_eligible = product_count >= 3
        insufficient_data_reason = None
        if product_count == 0:
            insufficient_data_reason = "当前查询范围内无商品记录"
        elif not analysis_eligible:
            insufficient_data_reason = "当前查询范围内商品少于 3 条，无法形成稳定趋势"

        return ProductSummaryResponse(
            query_scope=QueryScope(**query.model_dump()),
            product_count=product_count,
            analysis_eligible=analysis_eligible,
            insufficient_data_reason=insufficient_data_reason,
            price_statistics=self._price_statistics(products),
            top_materials=self._top_materials(products),
            top_colors=self._top_colors(products),
            top_tags=self._top_tags(products),
            top_selling_points=self._top_selling_points(products),
            top_directions=self._top_directions(products) if analysis_eligible else [],
            grouped_summaries=self._grouped_summaries(products),
            sample_products=self._sample_products(products),
        )

    def _price_statistics(self, products: list[Product]) -> PriceStatistics:
        prices = [product.price_amount for product in products if product.price_amount is not None]
        if not prices:
            return PriceStatistics()
        as_float = [float(price) for price in prices]
        return PriceStatistics(
            min=min(as_float),
            median=float(median(as_float)),
            max=max(as_float),
            average=round(sum(as_float) / len(as_float), 2),
        )

    def _top_materials(self, products: list[Product]) -> list[RankedItem]:
        counter: Counter[str] = Counter()
        for product in products:
            for material in product.materials:
                counter[material.material_name] += 1
        return self._rank_counter(counter)

    def _top_colors(self, products: list[Product]) -> list[RankedItem]:
        counter = Counter(product.color for product in products if product.color)
        return self._rank_counter(counter)

    def _top_tags(self, products: list[Product]) -> list[RankedItem]:
        counter: Counter[tuple[str, str]] = Counter()
        for product in products:
            for tag in product.tags:
                counter[(tag.tag_code, tag.tag_name)] += 1
        return [
            RankedItem(code=code, name=name, product_count=count)
            for (code, name), count in counter.most_common(10)
        ]

    def _top_selling_points(self, products: list[Product]) -> list[RankedItem]:
        counter: Counter[tuple[str, str]] = Counter()
        for product in products:
            for point in product.selling_points:
                counter[(point.point_code, point.point_name)] += 1
        return [
            RankedItem(code=code, name=name, product_count=count)
            for (code, name), count in counter.most_common(10)
        ]

    def _top_directions(self, products: list[Product]) -> list[DirectionSummary]:
        prices = [product.price_amount for product in products if product.price_amount is not None]
        median_price = Decimal(str(median(prices))) if prices else None
        summaries = [
            self._direction_summary(definition, products, median_price)
            for definition in load_direction_definitions().directions
        ]
        return sorted(
            [summary for summary in summaries if summary.tag_product_count >= 3],
            key=lambda item: item.score,
            reverse=True,
        )[:3]

    def _direction_summary(
        self,
        definition: DirectionDefinition,
        products: list[Product],
        median_price: Decimal | None,
    ) -> DirectionSummary:
        tag_product_ids: set[int] = set()
        point_product_ids: set[int] = set()
        mid_high_product_ids: set[int] = set()
        sample_products: list[str] = []

        for product in products:
            tag_hit = any(tag.tag_code in definition.tag_codes for tag in product.tags)
            point_hit = any(
                point.point_code in definition.selling_point_codes
                for point in product.selling_points
            )
            if tag_hit:
                tag_product_ids.add(product.id)
            if point_hit:
                point_product_ids.add(product.id)
            if tag_hit or point_hit:
                if product.product_name not in sample_products:
                    sample_products.append(product.product_name)
                if (
                    median_price is not None
                    and product.price_amount is not None
                    and product.price_amount >= median_price
                ):
                    mid_high_product_ids.add(product.id)

        score = (
            1.0 * len(tag_product_ids)
            + 0.8 * len(point_product_ids)
            + 0.3 * len(mid_high_product_ids)
        )
        return DirectionSummary(
            direction_code=definition.direction_code,
            direction_name=definition.direction_name,
            score=round(score, 2),
            tag_product_count=len(tag_product_ids),
            selling_point_product_count=len(point_product_ids),
            mid_high_price_product_count=len(mid_high_product_ids),
            sample_products=sample_products[:3],
        )

    def _grouped_summaries(self, products: list[Product]) -> list[GroupedSummary]:
        counter = Counter((product.category_code, product.season_code) for product in products)
        return [
            GroupedSummary(
                category_code=category_code,
                season_code=season_code,
                product_count=count,
            )
            for (category_code, season_code), count in sorted(counter.items())
        ]

    def _sample_products(self, products: list[Product]) -> list[SampleProduct]:
        return [
            SampleProduct(
                id=product.id,
                product_name=product.product_name,
                category_code=product.category_code,
                season_code=product.season_code,
                price_amount=product.price_amount,
                color=product.color,
                data_captured_at=product.data_captured_at,
                dataset_version=product.dataset_version,
            )
            for product in products[:10]
        ]

    def _rank_counter(self, counter: Counter[str]) -> list[RankedItem]:
        return [
            RankedItem(name=name, product_count=count) for name, count in counter.most_common(10)
        ]
