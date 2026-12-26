from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_ok():
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"


def test_validation_returns_400():
    resp = client.post("/events", json={"device_id": "s1"})
    assert resp.status_code == 400
    assert resp.json()["error"] == "Bad Request"
