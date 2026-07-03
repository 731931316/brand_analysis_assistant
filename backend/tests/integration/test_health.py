from fastapi.testclient import TestClient

from app.main import create_app


def test_health_returns_ok() -> None:
    client = TestClient(create_app())

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["x-request-id"].startswith("req_")


def test_validation_error_uses_unified_shape() -> None:
    app = create_app()

    @app.get("/needs-int")
    async def needs_int(value: int) -> dict[str, int]:
        return {"value": value}

    client = TestClient(app)

    response = client.get("/needs-int", params={"value": "not-an-int"})

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["request_id"].startswith("req_")
    assert body["details"]["errors"]
