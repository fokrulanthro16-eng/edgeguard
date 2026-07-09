# Architecture

EdgeGuard's backend follows **hexagonal architecture** (ports & adapters): domain logic has no knowledge of FastAPI, SQLite, `llama.cpp`, OpenCV, or any other infrastructure detail. Everything infrastructure-shaped is written against an abstract interface and wired together at a single composition root.

```
                         ┌─────────────────────────┐
                         │        API layer        │   FastAPI routes, WebSocket
                         │  (app/api)               │   manager, Pydantic DTOs
                         └───────────┬─────────────┘
                                     │ depends on
                         ┌───────────▼─────────────┐
                         │      Service layer       │   Orchestration: DetectionService,
                         │  (app/services)          │   MonitorService, LlmService, ...
                         └───────────┬─────────────┘
                    depends on       │       depends on
        ┌────────────────────────────┼────────────────────────────┐
┌───────▼────────┐          ┌────────▼────────┐          ┌────────▼────────┐
│   Detectors     │          │  Repositories    │          │      Infra       │
│ (app/detectors) │          │(app/repositories)│          │  (app/infra)     │
│ regex, heuristic│          │ SQLite, JSON file│          │ llama.cpp engine,│
│ PII scoring      │          │                  │          │ prompt/response  │
└─────────────────┘          └──────────────────┘          │ caches           │
                                                            └──────────────────┘
                         ┌─────────────────────────┐
                         │      Domain layer        │   Framework-agnostic
                         │  (app/domain)             │   dataclasses & enums
                         └─────────────────────────┘
```

## Layers

### Domain (`app/domain`)
Pure Python dataclasses and enums with zero external dependencies: `Match`, `Detection`, `AppSettings`, `SystemStats`, `RiskLevel`, `SensitiveDataType`, etc. Nothing here imports FastAPI, SQLite, or any infra library. This is the vocabulary the rest of the app speaks.

### Detectors (`app/detectors`)
- `regex_patterns.py` -- one compiled pattern per `SensitiveDataType`, plus structural validators (`luhn_check` for card numbers, `iban_check` via ISO 7064 mod-97-10).
- `heuristics.py` -- Shannon entropy, placeholder-string filtering, keyword-proximity confidence boosts, risk-level mapping.
- `pii_detector.py` -- composes regex + structural + heuristic scoring into a single `Detector`, with overlap deduplication so one string isn't reported twice under two categories.

### Infra (`app/infra`)
Everything that talks to a heavy external dependency, imported lazily so the app can start (and most tests can run) without `llama-cpp-python`, `opencv`, `mss`, or `pytesseract` installed:
- `llama_engine.py` -- wraps `llama_cpp.Llama`, owns the structured-JSON system prompt, streaming generation, context-window truncation, and a heuristic fallback if the model produces unparseable output.
- `prompt_cache.py` / `response_cache.py` -- fingerprint-based warm-prompt tracking and an LRU+TTL cache so identical text isn't re-verified by the LLM repeatedly.

### Services (`app/services`)
Orchestration layer -- the only place business rules live:
- `detection_service.py` -- the core pipeline. Runs the heuristic detector, decides whether LLM verification is warranted, combines both signals (a structurally-confirmed match, e.g. a Luhn-valid card number, can never be downgraded by an uncertain LLM opinion), and persists + publishes only genuinely sensitive results.
- `monitor_service.py` -- background asyncio loop ticking screen (and optionally webcam) capture on an interval, feeding frames through OCR into `DetectionService`. Each tick is wrapped in its own try/except so one bad frame never kills the loop.
- `capture_service.py`, `ocr_service.py`, `webcam_service.py`, `settings_service.py`, `history_service.py`, `system_service.py` -- one clear responsibility each.

### Repositories (`app/repositories`)
Abstract `Repository[T]` with two concrete implementations: `SettingsRepository` (JSON file) and `HistoryRepository` (SQLite). Only `Match.redacted()` output is ever persisted -- raw sensitive values never touch disk.

### API (`app/api`)
FastAPI routers, Pydantic v2 request/response schemas, and the `WebSocketManager` that bridges the internal event bus to connected clients. Routes are thin: they resolve dependencies via `Depends(get_*_service)` and translate between DTOs and domain entities.

## Cross-cutting concerns

### Dependency injection
`app/core/di.py` defines a single `Container` class that constructs every repository, detector, infra client, and service exactly once, wiring concrete implementations into service constructors that only know about abstract interfaces. `app/api/deps.py` exposes each service to FastAPI via a `Depends(get_container().x)`-style function, so route handlers never construct anything themselves.

### Event bus
`app/core/event_bus.py` is a minimal asyncio-native pub/sub bus. Services publish domain events (`DETECTION_CREATED`, `MONITOR_STARTED`, `SETTINGS_UPDATED`, `SYSTEM_STATS_UPDATED`, ...) without knowing who -- if anyone -- is listening. The `WebSocketManager` subscribes to every event type and fans them out to connected `/ws/events` and `/ws/alerts` clients. This keeps services testable in isolation and decouples "something happened" from "tell the browser."

### Privacy by construction
`Match.value` (the raw sensitive string) exists only transiently in memory during a single scan. Every downstream consumer -- the SQLite history store, the WebSocket broadcast, application logs -- only ever sees `Match.redacted()`, a masked representation. This isn't a policy enforced by review; it's enforced by the DTOs and repository methods simply not accepting the raw field.

### Lazy imports for heavy/optional dependencies
`llama_cpp`, `cv2`, `mss`, and `pytesseract` are imported inside the functions that use them, not at module load time. This means:
- The API server starts and `/health`/`/system` work even with no GGUF model file present.
- Most of the test suite runs without any of these packages installed.
- ARM builds that skip webcam support (no OpenCV) or run pure llama.cpp without OCR still boot cleanly.

## Frontend architecture

The Next.js 15 App Router frontend is a thin, fully client-driven dashboard:
- `lib/api-client.ts` -- typed fetch wrapper for every REST endpoint.
- `lib/websocket-client.ts` -- a reconnecting WebSocket client with capped exponential backoff.
- `store/*` (Zustand) -- `monitor-store` (system stats, monitor state, WS connection status), `alerts-store` (rolling detection feed + confidence graph points), `settings-store`.
- `hooks/*` -- `useEventStream` wires the WebSocket client into the stores (mounted once at the app root); `useMonitor`, `useSettings`, `useHistory` provide component-facing state + actions.
- `components/ui/*` -- hand-rolled ShadCN-style primitives (Radix UI + Tailwind + `class-variance-authority`).
- `components/dashboard/*` -- the actual product surface: the power button, status panel, confidence graph, alerts feed, settings form, history table.

The frontend never talks to anything but `127.0.0.1:8000` (see `next.config.mjs`'s CSP `connect-src`), enforced both by convention and by the browser itself.
