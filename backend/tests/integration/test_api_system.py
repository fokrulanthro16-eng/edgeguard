"""Integration tests for GET /system."""

from __future__ import annotations


def test_system_stats_have_expected_shape(client):
    response = client.get("/system")
    assert response.status_code == 200
    body = response.json()
    assert 0.0 <= body["cpu_percent"] <= 100.0
    assert 0.0 <= body["ram_percent"] <= 100.0
    assert body["detection_engine_ready"] is True  # deterministic engine, always ready
    assert isinstance(body["ocr_available"], bool)
    assert isinstance(body["screen_capture_available"], bool)
    assert isinstance(body["camera_available"], bool)
    assert body["active_rules_count"] > 0
    assert body["monitor_state"] == "stopped"
    assert body["architecture"]
