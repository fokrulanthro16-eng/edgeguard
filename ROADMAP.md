# Roadmap

EdgeGuard's first release focuses on a complete, correct, privacy-preserving core loop: capture -> detect -> alert, fully local. The detection engine itself is now a completed milestone: a deterministic, rule-based scanner (regex + structural/checksum validation + entropy and keyword-context scoring) covering 28 sensitive-data categories, with zero model dependency, zero downloads, and zero network calls. Everything below is future work, roughly ordered by expected value.

## Near-term

- **Detector coverage expansion**: additional regional ID formats (national insurance numbers, VAT IDs, more passport formats), additional cloud-provider secret formats (GCP service account keys, generic high-entropy token detection tuned per-vendor).
- **Per-application scoping**: let users exclude specific windows/applications from screen capture (e.g. never capture a password manager's own window) rather than only a global on/off toggle.
- **Redaction overlay**: instead of only alerting, optionally auto-blur the detected region on a preview thumbnail in the alerts feed so the user can confirm what was caught without the raw value ever being displayed either.
- **Multi-monitor support**: capture and independently monitor each connected display.

## Mid-term

- **Webcam document detection improvements**: refine the existing OpenCV contour-based heuristic for "physical document held up to camera" (better edge/rectangle detection, glare/skew handling) rather than relying on OCR alone.
- **Native menu-bar / system-tray companion app**: a minimal always-on-top status indicator subscribing to `/ws/alerts`, for users who don't want a browser tab open.
- **User-correction feedback loop**: let users mark a detection as a false positive/negative from the alerts feed, and feed that back into per-user allowlist/confidence-threshold suggestions -- fully local, no data leaves the device.

## Long-term / exploratory

- **Plugin system for custom detectors**: let organizations add proprietary internal-format detectors (e.g. an internal employee ID format) without forking the codebase, beyond what the existing user-defined custom rules support.
- **Mobile companion (Android/iOS)** for screen-mirroring scenarios, subject to platform screen-capture API constraints and the same zero-network guarantee.

## Explicitly not planned

- Cloud sync of history, settings, or alerts. This is inherent to the project's privacy model, not a missing feature.
- Any form of usage analytics or crash telemetry phoning home, opt-in or otherwise.

Have a request that isn't here? Open an issue -- see [CONTRIBUTING.md](CONTRIBUTING.md).
