# Architecture

EdgeGuard's backend follows **hexagonal architecture** (ports & adapters): domain logic has no knowledge of FastAPI, SQLite, OpenCV, or any other infrastructure detail. Everything infrastructure-shaped is written against an abstract interface and wired together at a single composition root.

```
                         ┌─────────────────────────┐
                         │        API layer        │   FastAPI routes, WebSocket
                         │  (app/api)               │   manager, Pydantic DTOs
                         └───────────┬─────────────┘
                                     │ depends on
                         ┌───────────▼─────────────┐
                         │      Service layer       │   Orchestration: DetectionService,
                         │  (app/services)          │   MonitorService, SettingsService, ...
                         └───────────┬─────────────┘
                          depends on       │
                  ┌────────────────────────┼──────────────────────┐
        ┌─────────▼───────┐       ┌────────▼────────┐    ┌────────▼────────┐
        │   Detectors      │       │  Repositories    │    │  OCR / capture   │
        │ (app/detectors)  │       │(app/repositories)│    │  (app/services)  │
        │ regex, structural│       │ SQLite, JSON file│    │  Tesseract OCR,  │
        │ validation,      │       │                  │    │  mss screen      │
        │ entropy/context  │       │                  │    │  capture, webcam │
        │ scoring          │       │                  │    │                  │
        └──────────────────┘       └──────────────────┘    └──────────────────┘
                         ┌─────────────────────────┐
                         │      Domain layer        │   Framework-agnostic
                         │  (app/domain)             │   dataclasses & enums
                         └─────────────────────────┘
```

## Layers

### Domain (`app/domain`)
Pure Python dataclasses and enums with zero external dependencies: `Match`, `Detection`, `AppSettings`, `SystemStats`, `RiskLevel`, `SensitiveDataType`, etc. Nothing here imports FastAPI, SQLite, or any infra library. This is the vocabulary the rest of the app speaks.

### Detectors (`app/detectors`)
EdgeGuard's entire detection engine -- deterministic, rule-based, no model, no network call:
- `regex_patterns.py` -- one compiled pattern per `SensitiveDataType` (28 categories), plus structural validators: `luhn_check` for card numbers, `iban_check` via ISO 7064 mod-97-10, `jwt_structure_valid` (base64url-decodes header/payload and confirms they parse as JSON), `is_valid_ipv4` (octet-range check) and `is_routable_ip` (private/loopback vs. publicly-routable distinction).
- `heuristics.py` -- `shannon_entropy` to separate random secrets from placeholder text (`your_api_key_here` scores low, a real API key scores high), `looks_like_placeholder`/`has_repeated_or_sequential_digits` denylists, `keyword_proximity_boost`/`context_score_adjustment` to boost confidence near words like "password"/"secret"/"bearer" and demote it near "example"/"localhost"/"fixture", and `risk_level_for`/`max_risk` to map (data type, confidence) to a `RiskLevel`.
- `pii_detector.py` -- `PiiDetector`, the single `Detector` implementation. Runs every enabled pattern (plus any user-defined custom rules) over the input text, applies the structural/entropy/context scoring above, deduplicates overlapping spans (keeping the highest-confidence match), and returns `Match` objects with a calibrated confidence and a human-readable `reason`. Everything runs in-process in well under a millisecond per KB of text.

### Services (`app/services`)
Orchestration layer -- the only place business rules live:
- `detection_service.py` -- the core pipeline: scan (`PiiDetector.detect()`, reading live settings for enabled categories/custom rules/allowlist/confidence threshold on every call) -> aggregate risk -> suppress repeated identical alerts within `detection_cooldown_seconds` -> persist to history (unless disabled) -> publish a `DETECTION_CREATED` event.
- `monitor_service.py` -- background asyncio loop ticking screen (and optionally webcam) capture on an interval, feeding frames through OCR into `DetectionService`. Each tick is wrapped in its own try/except so one bad frame never kills the loop.
- `capture_service.py` (screen capture via `mss`), `ocr_service.py` (text extraction via `pytesseract`/Tesseract), `webcam_service.py`, `settings_service.py`, `history_service.py`, `system_service.py` -- one clear responsibility each. The heavy optional dependencies (`opencv`, `mss`, `pytesseract`) are imported lazily inside the methods that use them, so the app and most of the test suite run without any of them installed.

### Repositories (`app/repositories`)
Abstract `Repository[T]` with two concrete implementations: `SettingsRepository` (JSON file) and `HistoryRepository` (SQLite). Only `Match.redacted()` output is ever persisted -- raw sensitive values never touch disk.

### API (`app/api`)
FastAPI routers, Pydantic v2 request/response schemas, and the `WebSocketManager` that bridges the internal event bus to connected clients. Routes are thin: they resolve dependencies via `Depends(get_*_service)` and translate between DTOs and domain entities.

## Cross-cutting concerns

### Dependency injection
`app/core/di.py` defines a single `Container` class that constructs every repository, detector, and service exactly once, wiring concrete implementations into service constructors that only know about abstract interfaces. `app/api/deps.py` exposes each service to FastAPI via a `Depends(get_container().x)`-style function, so route handlers never construct anything themselves.

### Event bus
`app/core/event_bus.py` is a minimal asyncio-native pub/sub bus. Services publish domain events (`DETECTION_CREATED`, `MONITOR_STARTED`, `SETTINGS_UPDATED`, `SYSTEM_STATS_UPDATED`, ...) without knowing who -- if anyone -- is listening. The `WebSocketManager` subscribes to every event type and fans them out to connected `/ws/events` and `/ws/alerts` clients. This keeps services testable in isolation and decouples "something happened" from "tell the browser."

### Privacy by construction
`Match.value` (the raw sensitive string) exists only transiently in memory during a single scan. Every downstream consumer -- the SQLite history store, the WebSocket broadcast, application logs -- only ever sees `Match.redacted()`, a masked representation. This isn't a policy enforced by review; it's enforced by the DTOs and repository methods simply not accepting the raw field.

### Lazy imports for heavy/optional dependencies
`cv2`, `mss`, and `pytesseract` are imported inside the functions that use them, not at module load time. This means:
- The API server starts and `/health`/`/system` work even if Tesseract isn't installed on the host -- `ocr_available`/`screen_capture_available`/`camera_available` in `SystemStatsResponse` simply report `false`.
- Most of the test suite runs without any of these packages installed.
- The detection engine itself (`app/detectors`) has zero dependency on any of these -- `POST /detect/text` works even on a host with no OCR/capture support at all.

## Frontend architecture

The Next.js 15 App Router frontend is a thin, fully client-driven dashboard:
- `lib/api-client.ts` -- typed fetch wrapper for every REST endpoint.
- `lib/websocket-client.ts` -- a reconnecting WebSocket client with capped exponential backoff.
- `store/*` (Zustand) -- `monitor-store` (system stats, monitor state, WS connection status), `alerts-store` (rolling detection feed + confidence graph points), `settings-store`.
- `hooks/*` -- `useEventStream` wires the WebSocket client into the stores (mounted once at the app root); `useMonitor`, `useSettings`, `useHistory` provide component-facing state + actions.
- `components/ui/*` -- hand-rolled ShadCN-style primitives (Radix UI + Tailwind + `class-variance-authority`).
- `components/dashboard/*` -- the actual product surface: the power button, status panel, confidence graph, alerts feed, settings form, history table.

The frontend never talks to anything but `127.0.0.1:8000` (see `next.config.mjs`'s CSP `connect-src`), enforced both by convention and by the browser itself.
