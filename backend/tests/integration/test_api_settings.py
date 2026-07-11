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


def test_post_settings_updates_custom_rules(client):
    response = client.post(
        "/settings",
        json={"custom_rules": [{"name": "ticket_id", "pattern": r"TICKET-\d{5,}", "confidence": 0.8}]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["custom_rules"] == [
        {"name": "ticket_id", "pattern": r"TICKET-\d{5,}", "enabled": True, "confidence": 0.8}
    ]

    refetched = client.get("/settings").json()
    assert refetched["custom_rules"][0]["name"] == "ticket_id"


def test_post_settings_updates_allowlist_patterns(client):
    response = client.post("/settings", json={"allowlist_patterns": ["jane.doe@example.com"]})
    assert response.status_code == 200
    assert response.json()["allowlist_patterns"] == ["jane.doe@example.com"]


def test_post_settings_updates_confidence_threshold(client):
    response = client.post("/settings", json={"confidence_threshold": 0.75})
    assert response.status_code == 200
    assert response.json()["confidence_threshold"] == 0.75


def test_post_settings_rejects_out_of_range_confidence_threshold(client):
    response = client.post("/settings", json={"confidence_threshold": 1.5})
    assert response.status_code == 422


def test_post_settings_updates_history_enabled(client):
    response = client.post("/settings", json={"history_enabled": False})
    assert response.status_code == 200
    assert response.json()["history_enabled"] is False


def test_post_settings_can_disable_a_detection_category(client):
    response = client.post("/settings", json={"enabled_data_types": ["email"]})
    assert response.status_code == 200
    assert response.json()["enabled_data_types"] == ["email"]
