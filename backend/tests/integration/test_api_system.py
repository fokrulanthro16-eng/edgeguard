"""Integration tests for GET /system."""

from __future__ import annotations


def test_system_stats_have_expected_shape(client):
    response = client.get("/system")
    assert response.status_code == 200
    body = response.json()
    assert 0.0 <= body["cpu_percent"] <= 100.0
    assert 0.0 <= body["ram_percent"] <= 100.0
    assert body["model_loaded"] is False  # no GGUF model file present in test env
    assert body["monitor_state"] == "stopped"
    assert body["architecture"]
