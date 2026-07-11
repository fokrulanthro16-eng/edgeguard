# EdgeGuard

**A privacy-first, fully offline screen-monitoring assistant that watches your screen locally and warns you before sensitive information leaks.**

EdgeGuard runs entirely on your own device. There is no cloud backend, no telemetry, no analytics, and no account. It captures your screen at a configurable interval, runs OCR over the extracted text, scans it with a deterministic, rule-based sensitive-data detection engine (regex + structural/checksum validation + entropy and keyword-context scoring -- no AI model, no model download), and surfaces the result on a live local dashboard -- all without a single byte leaving your machine.

<p align="center">
  <img alt="risk levels" src="https://img.shields.io/badge/privacy-100%25%20local-10b981">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-blue">
  <img alt="platforms" src="https://img.shields.io/badge/arch-x86__64%20%7C%20arm64-informational">
</p>

## Why

Screen sharing, pair programming, live-streaming, and remote support sessions are constant opportunities to accidentally expose a password, an API key, a customer's PII, or a private key. Cloud-based DLP (data loss prevention) tools solve this by uploading your screen to a third party -- which is precisely the kind of exposure they claim to prevent. EdgeGuard exists to do the same job with zero network exposure.

## Features

- **Real-time screen monitoring** -- captures the screen every 500ms (configurable), OCRs it, and scans the extracted text
- **28 categories of sensitive data** detected: emails, passwords, credit cards, phone numbers, API keys, AWS/Azure/Google API keys, GitHub tokens, JWTs, OAuth/bearer tokens, private/SSH keys, IP/MAC addresses, passport numbers, national IDs, driving licenses, bank accounts, IBANs, crypto wallets, personal names, medical information, source-code secrets, DB connection strings, env secrets, URLs with embedded credentials, and user-defined custom rules
- **Deterministic detection pipeline**: compiled regex per category, structural/checksum validation where applicable (Luhn for card numbers, ISO 7064 mod-97 for IBANs, base64url+JSON structural parsing for JWTs, octet-range validation for IPv4), Shannon-entropy scoring to separate real secrets from placeholders, and keyword-proximity context scoring -- no AI model involved, nothing to download, sub-millisecond per KB of text
- **Optional webcam monitoring** (off by default) to catch physical documents held up to the camera
- **Live dashboard**: one giant Start/Stop button, live CPU/RAM/engine status, a rolling confidence graph, and a real-time alerts feed over WebSockets
- **On-demand scanning** via REST for arbitrary text or images, independent of continuous monitoring
- **Custom rules & allowlisting**: add your own regex-based detection rules and mark known-safe values so they're never flagged, both live-editable from Settings without a restart
- **Privacy-safe history**: only redacted previews and metadata are ever persisted -- raw matched values never touch disk, and history can be disabled entirely
- **Runs anywhere Python 3.12 + Tesseract run**: pure-Python detection engine, x86_64 and ARM64 both fully supported with no architecture-specific tuning required
- **Nothing leaves your machine**: strict CSP, no external `connect-src`, no analytics SDKs, no update-checkers phoning home

## Architecture at a glance

```
frontend/   Next.js 15 dashboard (React 19, TypeScript, Tailwind, ShadCN UI)
backend/    FastAPI service (hexagonal architecture, DI, event bus, WebSockets)
docs/       Architecture, API, install, security, and ARM optimization guides
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full breakdown.

## Quick start

```bash
# 1. Backend
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000

# 2. Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`, click the big button, and EdgeGuard starts watching your screen. No model download, no GPU, no internet connection required at any point.

Full setup instructions are in [docs/INSTALL.md](docs/INSTALL.md).

## Documentation

| Doc | Contents |
|---|---|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Hexagonal architecture, layers, data flow, design decisions |
| [API.md](docs/API.md) | Full REST + WebSocket API reference |
| [INSTALL.md](docs/INSTALL.md) | Platform-by-platform setup, including ARM64 |
| [ARM_OPTIMIZATION.md](docs/ARM_OPTIMIZATION.md) | ARM64 considerations for the detection engine |
| [SECURITY.md](docs/SECURITY.md) | Threat model, privacy guarantees, responsible disclosure |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Dev environment, coding standards, PR process |
| [ROADMAP.md](ROADMAP.md) | Planned work |

## Privacy guarantee

No telemetry. No analytics. No internet access required, ever -- there is no model to download and nothing to phone home to. No cloud calls. No hidden requests. Every request EdgeGuard's backend or frontend makes stays on `127.0.0.1`. You can verify this yourself -- the entire codebase is open source, and [SECURITY.md](docs/SECURITY.md) documents exactly where every network boundary is (or, rather, isn't).

## License

MIT -- see [LICENSE](LICENSE).
