from fastapi.testclient import TestClient

from app.main import app
from app.seed import planted_addresses

client = TestClient(app)


def test_health(seeded_db) -> None:
    response = client.get("/v1/health")
    assert response.status_code == 200
    assert response.json()["database"] == "ok"


def test_sync_screen_then_cache_hit(seeded_db) -> None:
    address = planted_addresses()["mixer_counterparty"]
    first = client.post("/v1/screens", json={"address": address, "sync": True})
    assert first.status_code == 200
    body = first.json()
    assert body["cache"] == "miss"
    assert body["result"]["risk_score"] >= 25

    second = client.post("/v1/screens", json={"address": address, "sync": True})
    assert second.status_code == 200
    assert second.json()["cache"] == "hit"

    stats = client.get("/v1/stats")
    assert stats.json()["hits"] >= 1


def test_unknown_wallet_404(seeded_db) -> None:
    response = client.post(
        "/v1/screens",
        json={"address": "0x" + "ab" * 20, "sync": True},
    )
    assert response.status_code == 404
