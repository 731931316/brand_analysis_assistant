from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import Brand, ChatMessage, ChatSession, Product, ToolCallLog


def test_initial_metadata_contains_expected_tables() -> None:
    table_names = set(Base.metadata.tables)

    assert {
        "brands",
        "products",
        "product_materials",
        "product_tags",
        "product_selling_points",
        "chat_sessions",
        "chat_messages",
        "tool_call_logs",
    }.issubset(table_names)
    assert "categories" not in table_names


def test_business_ids_and_external_ids_follow_project_contract() -> None:
    assert Brand.__table__.columns["id"].primary_key
    assert Product.__table__.columns["id"].primary_key
    assert ChatSession.__table__.columns["id"].primary_key
    assert ChatMessage.__table__.columns["id"].primary_key
    assert ToolCallLog.__table__.columns["id"].primary_key

    assert str(Brand.__table__.columns["id"].type) == "INTEGER"
    assert str(Product.__table__.columns["id"].type) == "INTEGER"
    assert str(ChatSession.__table__.columns["id"].type).startswith("VARCHAR")
    assert str(ChatMessage.__table__.columns["id"].type).startswith("VARCHAR")
    assert str(ToolCallLog.__table__.columns["id"].type).startswith("VARCHAR")


def test_create_all_creates_expected_sqlite_tables() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)

    Base.metadata.create_all(engine)

    assert "products" in inspect(engine).get_table_names()
    assert "tool_call_logs" in inspect(engine).get_table_names()


def test_chat_session_json_fields_are_persisted() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        chat_session = ChatSession(
            id="session_test",
            title="测试会话",
            latest_scope_json={"brand_name": "Brand A", "category_codes": ["knitwear"]},
            running_summary="用户正在分析 Brand A。",
        )
        session.add(chat_session)
        session.commit()

    with Session(engine) as session:
        saved = session.get(ChatSession, "session_test")
        assert saved is not None
        assert saved.latest_scope_json == {
            "brand_name": "Brand A",
            "category_codes": ["knitwear"],
        }
