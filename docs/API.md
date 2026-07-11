# API Reference

All endpoints are served from the local FastAPI backend at `http://127.0.0.1:8000` by default. There is no authentication by default since the server only binds to loopback; an optional shared-secret header (`X-API-Key`) can be enabled via `EDGEGUARD_API_KEY` if you expose the backend beyond localhost (not recommended).

Interactive OpenAPI docs are available at `http://127.0.0.1:8000/docs` whenever the backend is running in non-production mode.

## REST endpoints

### `GET /health`
Liveness check.

```json
{ "status": "ok", "app_name": "EdgeGuard", "version": "0.1.0", "environment": "development" }
```

### `GET /system`
Live host resource usage, detection engine readiness, and architecture info. Also broadcast every ~2s over `/ws/events` as a `system.stats_updated` event.

```json
{
  "cpu_percent": 12.4,
  "ram_percent": 41.2,
  "ram_used_mb": 6423.3,
  "ram_total_mb": 15589.1,
  "detection_engine_ready": true,
  "ocr_available": true,
  "screen_capture_available": true,
  "camera_available": false,
  "active_rules_count": 24,
  "monitor_state": "running",
  "uptime_seconds": 184.2,
  "architecture": "arm64 (Apple Silicon)",
  "timestamp": "2026-01-01T12:00:00Z"
}
```

### `GET /settings`
Returns the current `SettingsResponse`:

```json
{
  "monitor_interval_ms": 500,
  "webcam_enabled": false,
  "enabled_data_types": ["email", "password", "credit_card", "api_key"],
  "custom_rules": [
    { "name": "ticket_id", "pattern": "TICKET-\\d{5,}", "enabled": true, "confidence": 0.75 }
  ],
  "allowlist_patterns": ["test@example.com"],
  "confidence_threshold": 0.5,
  "history_enabled": true,
  "risk_threshold": "medium",
  "theme": "system",
  "notifications_enabled": true,
  "auto_blur_on_critical": true,
  "history_retention_days": 30,
  "detection_cooldown_seconds": 30.0
}
```

### `POST /settings`
Partial update -- send only the fields you want to change. All fields are validated (e.g. `monitor_interval_ms` must be 100-5000, `confidence_threshold` 0.0-1.0, `history_retention_days` 1-365, `detection_cooldown_seconds` 0.0-300.0). Changes to `enabled_data_types`, `custom_rules`, `allowlist_patterns`, and `confidence_threshold` take effect on the very next scan -- the detector reads live settings on every call.

```bash
curl -X POST http://127.0.0.1:8000/settings \
  -H "Content-Type: application/json" \
  -d '{"monitor_interval_ms": 750, "webcam_enabled": false}'
```

### `POST /monitor/start`
Starts the background monitoring loop. Returns `{ "state": "running" }`. Idempotent -- calling it while already running is a no-op that returns the current state.

### `POST /monitor/stop`
Stops the loop. Returns `{ "state": "stopped" }`.

### `POST /detect/text`
Runs the detection pipeline against arbitrary text without touching the continuous monitor.

```bash
curl -X POST http://127.0.0.1:8000/detect/text \
  -H "Content-Type: application/json" \
  -d '{"text": "contact me at jane@example.com"}'
```

Returns a `DetectionResponse` (see shape below).

### `POST /detect/image`
Multipart upload (`file` field). OCRs the image, then runs the same pipeline as `/detect/text`.

```bash
curl -X POST http://127.0.0.1:8000/detect/image -F "file=@screenshot.png"
```

### `GET /history`
Paginated detection history.

Query params: `limit` (1-500, default 50), `offset` (default 0), `risk_level`, `data_type`.

```json
{
  "items": [ /* DetectionResponse[] */ ],
  "total": 42,
  "limit": 50,
  "offset": 0
}
```

### `DELETE /history`
Clears all stored detection history. Returns `204 No Content`.

## `DetectionResponse` shape

```json
{
  "id": "41687d4a-db14-4f9b-9ce5-4c9035a1abf8",
  "created_at": "2026-01-01T12:00:00Z",
  "source": "screen",
  "matches": [
    {
      "data_type": "email",
      "value_redacted": "ja************om",
      "start": 14,
      "end": 30,
      "confidence": 0.95,
      "detector_name": "pii_heuristic_detector",
      "reason": "Matches email pattern (confidence boosted by nearby sensitive keyword)"
    }
  ],
  "text_excerpt": "contact me at ja...",
  "risk_level": "high",
  "confidence": 0.95,
  "suggested_action": "notify_user",
  "reason": "Matches email pattern (confidence boosted by nearby sensitive keyword)",
  "monitor_ref": null
}
```

Note `value_redacted` is the *only* representation of a matched value ever returned by the API -- the raw sensitive string never leaves the detection pipeline.

## WebSocket endpoints

### `ws://127.0.0.1:8000/ws/events`
Every event on the internal bus, JSON-encoded as `{ "type": "<event.type>", "payload": {...} }`:

| `type` | `payload` |
|---|---|
| `system.stats_updated` | `{ "stats": SystemStatsResponse }` |
| `monitor.started` / `monitor.stopped` / `monitor.error` | `{ "state": MonitorState }` |
| `detection.created` | `{ "detection": DetectionResponse }` |
| `settings.updated` | `{ "settings": SettingsResponse }` |

### `ws://127.0.0.1:8000/ws/alerts`
A filtered subset of the above: only `detection.created` events whose `risk_level` is at or above the user's configured `risk_threshold` setting. Intended for a lightweight "just tell me when something's wrong" client (e.g. a menu-bar notifier) that doesn't need the full stats firehose.

## Error format

Non-2xx responses return:

```json
{ "detail": "human-readable message" }
```

Validation errors (422) additionally include a Pydantic `errors` array describing each invalid field.
