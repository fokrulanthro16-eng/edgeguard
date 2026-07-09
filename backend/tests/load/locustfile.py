"""Locust load test for the EdgeGuard REST API.

Run against a live local instance (start the backend first):

    uvicorn app.main:app --port 8000 &
    locust -f tests/load/locustfile.py --host http://127.0.0.1:8000 \\
           --headless -u 20 -r 5 -t 60s

This exercises the endpoints most likely to be hit repeatedly by the
frontend dashboard (system stats polling/WS fallback, on-demand text
scanning) and validates the rate limiter behaves sanely under load rather
than crashing the process.
"""

from __future__ import annotations

import random

from locust import HttpUser, between, task

SAMPLE_TEXTS = [
    "The weather today is sunny with a light breeze.",
    "Please contact me at jane.doe@example.com for details.",
    "AWS credentials: AKIAIOSFODNN7EXAMPLE",
    "Meeting notes: project deadline is next Friday.",
    "Card number: 4532015112830366 expires 12/29.",
]


class EdgeGuardUser(HttpUser):
    wait_time = between(0.2, 1.0)

    @task(5)
    def get_system_stats(self) -> None:
        self.client.get("/system", name="/system")

    @task(3)
    def get_health(self) -> None:
        self.client.get("/health", name="/health")

    @task(4)
    def detect_text(self) -> None:
        self.client.post(
            "/detect/text",
            json={"text": random.choice(SAMPLE_TEXTS), "use_llm_verification": False},
            name="/detect/text",
        )

    @task(2)
    def get_history(self) -> None:
        self.client.get("/history", params={"limit": 20}, name="/history")

    @task(1)
    def get_settings(self) -> None:
        self.client.get("/settings", name="/settings")
