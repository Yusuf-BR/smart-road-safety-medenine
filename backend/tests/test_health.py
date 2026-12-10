"""Health endpoint: the API and the database answer."""

from fastapi.testclient import TestClient

from app.main import app


def test_health_returns_ok(seeded):
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["app"] == "Smart Road Safety Médenine"


def test_docs_is_available(seeded):
    client = TestClient(app)
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200
