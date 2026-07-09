# Roadmap

EdgeGuard's first release focuses on a complete, correct, privacy-preserving core loop: capture -> detect -> alert, fully local. Everything below is future work, roughly ordered by expected value.

## Near-term

- **Detector coverage expansion**: additional regional ID formats (national insurance numbers, VAT IDs, more passport formats), additional cloud-provider secret formats (GCP service account keys, generic high-entropy token detection tuned per-vendor).
- **Per-application scoping**: let users exclude specific windows/applications from screen capture (e.g. never capture a password manager's own window) rather than only a global on/off toggle.
- **Redaction overlay**: instead of only alerting, optionally auto-blur the detected region on a preview thumbnail in the alerts feed so the user can confirm what was caught without the raw value ever being displayed either.
- **Multi-monitor support**: capture and independently monitor each connected display.

## Mid-term

- **ExecuTorch backend**: current LLM backend is `llama-cpp-python`; add ExecuTorch as a selectable alternative for platforms where it outperforms `llama.cpp` (particularly some mobile/edge NPUs), behind the same `LlmEngine` interface so the rest of the app is unaffected.
- **Model swapping UI**: let users pick among multiple local GGUF models from settings rather than editing `.env`, with automatic context-window/prompt-template adjustment per model family.
- **Webcam document detection improvements**: dedicated heuristics for "physical document held up to camera" (edge/rectangle detection) rather than relying on OCR alone.
- **Native menu-bar / system-tray companion app**: a minimal always-on-top status indicator subscribing to `/ws/alerts`, for users who don't want a browser tab open.

## Long-term / exploratory

- **On-device fine-tuning** of the verification model on user-corrected false positives/negatives (opt-in, fully local, no data leaves the device -- this is a bigger lift than it sounds given the privacy bar, so it's exploratory rather than committed).
- **Plugin system for custom detectors**: let organizations add proprietary internal-format detectors (e.g. an internal employee ID format) without forking the codebase.
- **Mobile companion (Android/iOS)** for screen-mirroring scenarios, subject to platform screen-capture API constraints and the same zero-network guarantee.

## Explicitly not planned

- Cloud sync of history, settings, or alerts. This is inherent to the project's privacy model, not a missing feature.
- Any form of usage analytics or crash telemetry phoning home, opt-in or otherwise.

Have a request that isn't here? Open an issue -- see [CONTRIBUTING.md](CONTRIBUTING.md).
