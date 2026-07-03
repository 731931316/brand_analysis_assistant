from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Brand, Product
from app.schemas.product import CandidateProductQuery, ProductSummaryQuery


class ProductRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_brand_by_name(self, brand_name: str) -> Brand | None:
        return self.session.scalar(select(Brand).where(Brand.name == brand_name))

    def list_products_for_summary(self, query: ProductSummaryQuery) -> list[Product]:
        return self._list_products(query)

    def list_products_for_candidates(self, query: CandidateProductQuery) -> list[Product]:
        return self._list_products(query)

    def _list_products(self, query: ProductSummaryQuery) -> list[Product]:
        statement = (
            select(Product)
            .join(Product.brand)
            .where(Brand.name == query.brand_name)
            .where(Product.category_code.in_(query.category_codes))
            .options(
                selectinload(Product.materials),
                selectinload(Product.tags),
                selectinload(Product.selling_points),
            )
            .order_by(Product.launch_date.desc().nullslast(), Product.id.asc())
        )

        if query.season_codes:
            statement = statement.where(Product.season_code.in_(query.season_codes))
        if query.start_date and query.end_date:
            statement = statement.where(
                Product.launch_date.between(query.start_date, query.end_date)
            )

        return list(self.session.scalars(statement).all())
