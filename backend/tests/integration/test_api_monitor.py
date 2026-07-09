"""Integration tests for POST /monitor/start and POST /monitor/stop."""

from __future__ import annotations


def test_monitor_start_then_stop(client):
    start_response = client.post("/monitor/start")
    assert start_response.status_code == 200
    assert start_response.json()["state"] == "running"

    stop_response = client.post("/monitor/stop")
    assert stop_response.status_code == 200
    assert stop_response.json()["state"] == "stopped"


def test_monitor_start_is_idempotent(client):
    first = client.post("/monitor/start")
    second = client.post("/monitor/start")
    assert first.json()["state"] == "running"
    assert second.json()["state"] == "running"
    client.post("/monitor/stop")


def test_monitor_stop_without_start_is_safe(client):
    response = client.post("/monitor/stop")
    assert response.status_code == 200
    assert response.json()["state"] == "stopped"
