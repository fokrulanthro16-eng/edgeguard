"""Integration tests for GET/POST /settings."""

from __future__ import annotations


def test_get_settings_returns_defaults(client):
    response = client.get("/settings")
    assert response.status_code == 200
    body = response.json()
    assert body["monitor_interval_ms"] == 500
    assert body["webcam_enabled"] is False


def test_post_settings_updates_and_persists(client):
    response = client.post("/settings", json={"monitor_interval_ms": 1000, "webcam_enabled": True})
    assert response.status_code == 200
    body = response.json()
    assert body["monitor_interval_ms"] == 1000
    assert body["webcam_enabled"] is True

    refetched = client.get("/settings").json()
    assert refetched["monitor_interval_ms"] == 1000


def test_post_settings_rejects_out_of_range_interval(client):
    response = client.post("/settings", json={"monitor_interval_ms": 50})
    assert response.status_code == 422


def test_post_settings_rejects_invalid_risk_threshold(client):
    response = client.post("/settings", json={"risk_threshold": "not_a_real_level"})
    assert response.status_code == 422
