from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint(
            "dataset_version", "external_product_id", name="uq_products_dataset_external"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id"), index=True)
    external_product_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product_name: Mapped[str] = mapped_column(String(300))
    category_code: Mapped[str] = mapped_column(String(80), index=True)
    sub_category_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    season_code: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    launch_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    price_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="CNY")
    color: Mapped[str | None] = mapped_column(String(80), nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    data_captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    dataset_version: Mapped[str] = mapped_column(String(80), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
    )

    brand = relationship("Brand", back_populates="products")
    materials = relationship(
        "ProductMaterial", back_populates="product", cascade="all, delete-orphan"
    )
    tags = relationship("ProductTag", back_populates="product", cascade="all, delete-orphan")
    selling_points = relationship(
        "ProductSellingPoint",
        back_populates="product",
        cascade="all, delete-orphan",
    )


class ProductMaterial(Base):
    __tablename__ = "product_materials"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    material_name: Mapped[str] = mapped_column(String(120))
    proportion: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)

    product = relationship("Product", back_populates="materials")


class ProductTag(Base):
    __tablename__ = "product_tags"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    tag_code: Mapped[str] = mapped_column(String(80), index=True)
    tag_name: Mapped[str] = mapped_column(String(120))

    product = relationship("Product", back_populates="tags")


class ProductSellingPoint(Base):
    __tablename__ = "product_selling_points"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    point_code: Mapped[str] = mapped_column(String(80), index=True)
    point_name: Mapped[str] = mapped_column(String(120))

    product = relationship("Product", back_populates="selling_points")
