"""Integration tests for POST /detect/text and POST /detect/image."""

from __future__ import annotations

import io

from tests.conftest import SAMPLE_TEXTS


def test_detect_text_flags_sensitive_content(client):
    response = client.post("/detect/text", json={"text": SAMPLE_TEXTS["aws_key"]})
    assert response.status_code == 200
    body = response.json()
    assert body["risk_level"] != "safe"
    assert any(m["data_type"] == "aws_key" for m in body["matches"])


def test_detect_text_clean_content_is_safe(client):
    response = client.post("/detect/text", json={"text": SAMPLE_TEXTS["clean"]})
    assert response.status_code == 200
    assert response.json()["risk_level"] == "safe"


def test_detect_text_rejects_empty_string(client):
    response = client.post("/detect/text", json={"text": ""})
    assert response.status_code == 422


def test_detect_text_response_never_contains_raw_value(client):
    response = client.post("/detect/text", json={"text": SAMPLE_TEXTS["email"]})
    body = response.json()
    for match in body["matches"]:
        assert "jane.doe@example.com" not in match["value_redacted"]
    assert "jane.doe@example.com" not in body["text_excerpt"]


def test_detect_text_dummy_card_number_is_not_flagged(client):
    response = client.post("/detect/text", json={"text": SAMPLE_TEXTS["dummy_card"]})
    body = response.json()
    assert not any(m["data_type"] == "credit_card" for m in body["matches"])


def test_detect_text_placeholder_api_key_is_not_flagged(client):
    response = client.post("/detect/text", json={"text": SAMPLE_TEXTS["placeholder_api_key"]})
    body = response.json()
    assert not any(m["data_type"] == "api_key" for m in body["matches"])


def test_detect_image_rejects_invalid_payload(client):
    fake_image = io.BytesIO(b"not a real image")
    response = client.post("/detect/image", files={"file": ("test.png", fake_image, "image/png")})
    assert response.status_code == 422
