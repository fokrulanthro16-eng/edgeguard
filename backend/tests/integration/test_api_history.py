"""Integration tests for GET /history and DELETE /history."""

from __future__ import annotations

from tests.conftest import SAMPLE_TEXTS


def test_history_starts_empty(client):
    response = client.get("/history")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["items"] == []


def test_history_lists_prior_detections(client):
    client.post("/detect/text", json={"text": SAMPLE_TEXTS["aws_key"]})
    response = client.get("/history")
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["matches"][0]["data_type"] == "aws_key"


def test_history_respects_limit(client):
    # Use distinct sensitive values so the cooldown/repeated-alert suppression
    # (which intentionally collapses repeats of the *same* detection) doesn't
    # collapse these three posts down to one history entry.
    for key in ("aws_key", "google_api_key", "github_token"):
        client.post("/detect/text", json={"text": SAMPLE_TEXTS[key]})
    response = client.get("/history", params={"limit": 2})
    assert len(response.json()["items"]) == 2
    assert response.json()["total"] == 3


def test_history_never_contains_raw_sensitive_value(client):
    client.post("/detect/text", json={"text": SAMPLE_TEXTS["email"]})
    response = client.get("/history")
    body = response.json()
    for item in body["items"]:
        assert "jane.doe@example.com" not in item["text_excerpt"]
        for match in item["matches"]:
            assert "jane.doe@example.com" not in match["value_redacted"]


def test_delete_history_clears_all_records(client):
    client.post("/detect/text", json={"text": SAMPLE_TEXTS["aws_key"]})
    delete_response = client.delete("/history")
    assert delete_response.status_code == 204

    response = client.get("/history")
    assert response.json()["total"] == 0
