from __future__ import annotations

import csv
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT
from app.db.models import Brand, Product, ProductMaterial, ProductSellingPoint, ProductTag
from app.db.session import SessionLocal

SEED_DIR = PROJECT_ROOT / "db" / "seeds"


def read_seed_csv(file_name: str) -> list[dict[str, str]]:
    with (SEED_DIR / file_name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def parse_optional_decimal(value: str) -> Decimal | None:
    return Decimal(value) if value else None


def parse_optional_date(value: str) -> date | None:
    return date.fromisoformat(value) if value else None


def parse_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value)


def upsert_brands(session: Session) -> dict[str, Brand]:
    brands_by_name: dict[str, Brand] = {}
    for row in read_seed_csv("brands.csv"):
        brand = session.scalar(select(Brand).where(Brand.name == row["name"]))
        if brand is None:
            brand = Brand(name=row["name"])
            session.add(brand)

        brand.country = row["country"] or None
        brand.positioning = row["positioning"] or None
        brands_by_name[brand.name] = brand

    session.flush()
    return brands_by_name


def upsert_products(session: Session, brands_by_name: dict[str, Brand]) -> dict[str, Product]:
    products_by_external_id: dict[str, Product] = {}
    for row in read_seed_csv("products.csv"):
        product = session.scalar(
            select(Product).where(
                Product.dataset_version == row["dataset_version"],
                Product.external_product_id == row["external_product_id"],
            )
        )
        if product is None:
            product = Product(
                external_product_id=row["external_product_id"],
                dataset_version=row["dataset_version"],
                data_captured_at=parse_datetime(row["data_captured_at"]),
                product_name=row["product_name"],
                category_code=row["category_code"],
                brand=brands_by_name[row["brand_name"]],
            )
            session.add(product)

        product.brand = brands_by_name[row["brand_name"]]
        product.product_name = row["product_name"]
        product.category_code = row["category_code"]
        product.sub_category_code = row["sub_category_code"] or None
        product.season_code = row["season_code"] or None
        product.launch_date = parse_optional_date(row["launch_date"])
        product.price_amount = parse_optional_decimal(row["price_amount"])
        product.currency = row["currency"] or "CNY"
        product.color = row["color"] or None
        product.source_url = row["source_url"] or None
        product.data_captured_at = parse_datetime(row["data_captured_at"])
        products_by_external_id[row["external_product_id"]] = product

    session.flush()
    return products_by_external_id


def replace_child_rows(session: Session, products_by_external_id: dict[str, Product]) -> None:
    product_ids = [product.id for product in products_by_external_id.values()]
    if product_ids:
        session.execute(delete(ProductMaterial).where(ProductMaterial.product_id.in_(product_ids)))
        session.execute(delete(ProductTag).where(ProductTag.product_id.in_(product_ids)))
        session.execute(
            delete(ProductSellingPoint).where(ProductSellingPoint.product_id.in_(product_ids))
        )

    for row in read_seed_csv("product_materials.csv"):
        session.add(
            ProductMaterial(
                product=products_by_external_id[row["external_product_id"]],
                material_name=row["material_name"],
                proportion=parse_optional_decimal(row["proportion"]),
            )
        )

    for row in read_seed_csv("product_tags.csv"):
        session.add(
            ProductTag(
                product=products_by_external_id[row["external_product_id"]],
                tag_code=row["tag_code"],
                tag_name=row["tag_name"],
            )
        )

    for row in read_seed_csv("product_selling_points.csv"):
        session.add(
            ProductSellingPoint(
                product=products_by_external_id[row["external_product_id"]],
                point_code=row["point_code"],
                point_name=row["point_name"],
            )
        )


def seed_demo_data(session: Session) -> None:
    brands_by_name = upsert_brands(session)
    products_by_external_id = upsert_products(session, brands_by_name)
    replace_child_rows(session, products_by_external_id)


def main() -> None:
    with SessionLocal() as session:
        seed_demo_data(session)
        session.commit()


if __name__ == "__main__":
    main()
