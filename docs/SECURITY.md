# Security

## Threat model

EdgeGuard's entire purpose is to sit close to your most sensitive on-screen data, so it holds itself to a stricter bar than a typical local dev tool. The threat model this document addresses:

1. **The tool itself must never become a new leak vector.** A DLP tool that phones home is worse than no DLP tool.
2. **A compromised or malicious frontend origin should not be able to exfiltrate data via the backend.** Handled via CSP and CORS scoping (below).
3. **A local, unprivileged process on the same machine should not be able to trivially read detection history or settings without also having the ability to just read your screen directly** -- i.e. we don't try to defend against a fully compromised local user account, since at that point the OS-level compromise is already total.
4. **Malformed input (a crafted image upload, a huge text blob) should not crash the service or exhaust memory.** Handled via input validation and size limits.

Out of scope: protecting against a compromised OS kernel, or physical access to an unlocked machine.

## Network boundary

The backend binds to `127.0.0.1` only (`app/main.py` / `uvicorn` invocation) -- not `0.0.0.0`. There is no code path anywhere in `backend/app` that opens an outbound HTTP, DNS, or socket connection. This is verifiable directly:

```bash
grep -rn "requests\.\|httpx\.\|urllib\|socket\.connect\|aiohttp" backend/app
```

There is no external I/O anywhere in the repo -- no download step, no update checker, no phone-home of any kind.

The frontend's `next.config.mjs` sets a `Content-Security-Policy` with `connect-src 'self' http://127.0.0.1:8000 ws://127.0.0.1:8000` -- the browser itself will refuse any fetch/WebSocket to any other origin, even if a bug or a compromised dependency tried to make one.

## No telemetry, no analytics

There are no analytics SDKs (no Segment, no Sentry, no PostHog, no Google Analytics) in either `backend/requirements.txt` or `frontend/package.json`. No crash reporter phones home. If you want crash visibility, point Python's standard `logging` module at a local file -- logs never leave the machine by default and never contain raw sensitive values (see below).

## Privacy-by-construction in the detection pipeline

- `Match.value` (the actual matched sensitive substring) is held only transiently in memory during a single detection pass.
- `Match.redacted()` -- a masked form showing only the first/last couple of characters -- is the *only* representation that reaches: SQLite history storage, WebSocket broadcasts, REST responses, and application logs.
- Screenshots and webcam frames captured for OCR are processed in memory and discarded immediately after text extraction; they are never written to disk.
- `HistoryRepository` stores `Detection` records (redacted matches + risk metadata), not raw captured images or full-resolution frame data.
- History persistence is entirely user-controllable: `history_enabled` (Settings) can disable it altogether, `history_retention_days` bounds how long records are kept, and `DELETE /history` clears everything on demand.

## Application-layer hardening

- **CSP**: `default-src 'none'`, explicit allow-lists per resource type, no `unsafe-inline` for scripts (see `next.config.mjs`).
- **Security headers**: `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` disabling camera/microphone/geolocation by default (camera is only requested if you explicitly enable webcam monitoring, via a separate browser permission prompt at that time).
- **Input validation**: every request body is a Pydantic v2 model with explicit field constraints (length limits, numeric ranges, enum membership). Image uploads are size-capped and content-type-checked before decoding.
- **Rate limiting**: an ASGI middleware (`app/api/middleware/rate_limit.py`) caps requests per IP per window on the REST API, defending against a runaway or buggy local client rather than a remote attacker (since the port isn't reachable remotely to begin with).

## Responsible disclosure

If you find a security issue -- especially anything that would let sensitive detection data leave the local machine, or let one local process read another's EdgeGuard data without OS-level file permissions already allowing it -- please report it privately rather than opening a public issue.

- Email the maintainers listed in the repository's `SECURITY` contact (see GitHub repository settings) or open a [GitHub Security Advisory](https://docs.github.com/en/code-security/security-advisories) (private by default) against this repository.
- Include: affected version/commit, reproduction steps, and impact.
- We aim to acknowledge reports within a few days and will credit reporters in the fix's release notes unless you'd prefer otherwise.

Please do not include real sensitive data (actual credentials, real PII) in a disclosure report -- synthetic examples reproduce the issue just as well.
