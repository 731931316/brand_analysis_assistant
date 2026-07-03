"""create initial data tables

Revision ID: 202607030001
Revises:
Create Date: 2026-07-03 00:00:01
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "202607030001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "brands",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("country", sa.String(length=100), nullable=True),
        sa.Column("positioning", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_brands_name"), "brands", ["name"], unique=True)

    op.create_table(
        "chat_sessions",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("latest_scope_json", sa.JSON(), nullable=True),
        sa.Column("running_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("brand_id", sa.Integer(), nullable=False),
        sa.Column("external_product_id", sa.String(length=100), nullable=True),
        sa.Column("product_name", sa.String(length=300), nullable=False),
        sa.Column("category_code", sa.String(length=80), nullable=False),
        sa.Column("sub_category_code", sa.String(length=80), nullable=True),
        sa.Column("season_code", sa.String(length=40), nullable=True),
        sa.Column("launch_date", sa.Date(), nullable=True),
        sa.Column("price_amount", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("color", sa.String(length=80), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("data_captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("dataset_version", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["brand_id"], ["brands.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "dataset_version",
            "external_product_id",
            name="uq_products_dataset_external",
        ),
    )
    op.create_index(op.f("ix_products_brand_id"), "products", ["brand_id"], unique=False)
    op.create_index(op.f("ix_products_category_code"), "products", ["category_code"], unique=False)
    op.create_index(
        op.f("ix_products_dataset_version"), "products", ["dataset_version"], unique=False
    )
    op.create_index(op.f("ix_products_season_code"), "products", ["season_code"], unique=False)

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("session_id", sa.String(length=64), nullable=False),
        sa.Column("role", sa.String(length=30), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("tool_name", sa.String(length=120), nullable=True),
        sa.Column("tool_result_summary_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["chat_sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_chat_messages_session_id"), "chat_messages", ["session_id"], unique=False
    )

    op.create_table(
        "product_materials",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("material_name", sa.String(length=120), nullable=False),
        sa.Column("proportion", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_product_materials_product_id"),
        "product_materials",
        ["product_id"],
        unique=False,
    )

    op.create_table(
        "product_selling_points",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("point_code", sa.String(length=80), nullable=False),
        sa.Column("point_name", sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_product_selling_points_point_code"),
        "product_selling_points",
        ["point_code"],
        unique=False,
    )
    op.create_index(
        op.f("ix_product_selling_points_product_id"),
        "product_selling_points",
        ["product_id"],
        unique=False,
    )

    op.create_table(
        "product_tags",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("tag_code", sa.String(length=80), nullable=False),
        sa.Column("tag_name", sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_product_tags_product_id"), "product_tags", ["product_id"], unique=False
    )
    op.create_index(op.f("ix_product_tags_tag_code"), "product_tags", ["tag_code"], unique=False)

    op.create_table(
        "tool_call_logs",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("session_id", sa.String(length=64), nullable=False),
        sa.Column("request_id", sa.String(length=80), nullable=False),
        sa.Column("tool_name", sa.String(length=120), nullable=False),
        sa.Column("tool_input_json", sa.JSON(), nullable=False),
        sa.Column("tool_result_summary_json", sa.JSON(), nullable=True),
        sa.Column("tool_status", sa.String(length=30), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["chat_sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_tool_call_logs_request_id"), "tool_call_logs", ["request_id"], unique=False
    )
    op.create_index(
        op.f("ix_tool_call_logs_session_id"), "tool_call_logs", ["session_id"], unique=False
    )
    op.create_index(
        op.f("ix_tool_call_logs_tool_name"), "tool_call_logs", ["tool_name"], unique=False
    )
    op.create_index(
        op.f("ix_tool_call_logs_tool_status"), "tool_call_logs", ["tool_status"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_tool_call_logs_tool_status"), table_name="tool_call_logs")
    op.drop_index(op.f("ix_tool_call_logs_tool_name"), table_name="tool_call_logs")
    op.drop_index(op.f("ix_tool_call_logs_session_id"), table_name="tool_call_logs")
    op.drop_index(op.f("ix_tool_call_logs_request_id"), table_name="tool_call_logs")
    op.drop_table("tool_call_logs")
    op.drop_index(op.f("ix_product_tags_tag_code"), table_name="product_tags")
    op.drop_index(op.f("ix_product_tags_product_id"), table_name="product_tags")
    op.drop_table("product_tags")
    op.drop_index(op.f("ix_product_selling_points_product_id"), table_name="product_selling_points")
    op.drop_index(op.f("ix_product_selling_points_point_code"), table_name="product_selling_points")
    op.drop_table("product_selling_points")
    op.drop_index(op.f("ix_product_materials_product_id"), table_name="product_materials")
    op.drop_table("product_materials")
    op.drop_index(op.f("ix_chat_messages_session_id"), table_name="chat_messages")
    op.drop_table("chat_messages")
    op.drop_index(op.f("ix_products_season_code"), table_name="products")
    op.drop_index(op.f("ix_products_dataset_version"), table_name="products")
    op.drop_index(op.f("ix_products_category_code"), table_name="products")
    op.drop_index(op.f("ix_products_brand_id"), table_name="products")
    op.drop_table("products")
    op.drop_table("chat_sessions")
    op.drop_index(op.f("ix_brands_name"), table_name="brands")
    op.drop_table("brands")
