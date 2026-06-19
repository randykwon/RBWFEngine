from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app

client = TestClient(app)


def test_demo_header_auth_can_be_disabled(monkeypatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("RBWF_ENABLE_DEMO_AUTH", "false")

    response = client.get("/api/workflows", headers={"x-demo-role": "admin"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
    assert response.json()["error"]["message"] == "Demo header authentication is disabled"

    get_settings.cache_clear()
