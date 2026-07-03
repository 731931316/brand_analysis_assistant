from app.api.errors import error_payload
from app.core.errors import ErrorCode


def test_error_payload_uses_unified_shape() -> None:
    payload = error_payload(
        code=ErrorCode.DATA_NOT_FOUND,
        message="未找到符合条件的商品数据",
        request_id="req_test",
        details={"field": "brand_name"},
    )

    assert payload == {
        "code": "DATA_NOT_FOUND",
        "message": "未找到符合条件的商品数据",
        "request_id": "req_test",
        "details": {"field": "brand_name"},
    }

