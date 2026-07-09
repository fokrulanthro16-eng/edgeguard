# EdgeGuard

**A privacy-first, fully offline AI assistant that watches your screen locally and warns you before sensitive information leaks.**

EdgeGuard runs entirely on your own device. There is no cloud backend, no telemetry, no analytics, and no account. It captures your screen at a configurable interval, runs OCR and a local pattern/heuristic detector over the extracted text, optionally verifies ambiguous matches with a quantized Gemma 2B model running through `llama.cpp`, and surfaces the result on a live local dashboard -- all without a single byte leaving your machine.

<p align="center">
  <img alt="risk levels" src="https://img.shields.io/badge/privacy-100%25%20local-10b981">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-blue">
  <img alt="platforms" src="https://img.shields.io/badge/arch-x86__64%20%7C%20arm64-informational">
</p>

## Why

Screen sharing, pair programming, live-streaming, and remote support sessions are constant opportunities to accidentally expose a password, an API key, a customer's PII, or a private key. Cloud-based DLP (data loss prevention) tools solve this by uploading your screen to a third party -- which is precisely the kind of exposure they claim to prevent. EdgeGuard exists to do the same job with zero network exposure.

## Features

- **Real-time screen monitoring** -- captures the screen every 500ms (configurable), OCRs it, and scans the extracted text
- **20 categories of sensitive data** detected: emails, passwords, credit cards, phone numbers, API keys, AWS/Azure keys, JWTs, OAuth tokens, private/SSH keys, IP addresses, passport numbers, national IDs, driving licenses, bank accounts, IBANs, crypto wallets, personal names, medical information, and source-code secrets
- **Hybrid detection pipeline**: fast regex + structural validation (Luhn, IBAN mod-97) + Shannon-entropy heuristics, escalated to a local Gemma 2B model only when the heuristic result is ambiguous
- **Optional webcam monitoring** (off by default) to catch physical documents held up to the camera
- **Live dashboard**: one giant Start/Stop button, live CPU/RAM/model status, a rolling confidence graph, and a real-time alerts feed over WebSockets
- **On-demand scanning** via REST for arbitrary text or images, independent of continuous monitoring
- **ARM64-optimized**: tuned build paths for Apple Silicon, Snapdragon X Elite, Raspberry Pi 5, Jetson, and Ampere, alongside standard x86_64 support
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
python scripts/download_model.py                     # fetches the quantized Gemma GGUF
uvicorn app.main:app --host 127.0.0.1 --port 8000

# 2. Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`, click the big button, and EdgeGuard starts watching your screen.

Full setup instructions (including ARM-specific `llama.cpp` build flags) are in [docs/INSTALL.md](docs/INSTALL.md).

## Documentation

| Doc | Contents |
|---|---|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Hexagonal architecture, layers, data flow, design decisions |
| [API.md](docs/API.md) | Full REST + WebSocket API reference |
| [INSTALL.md](docs/INSTALL.md) | Platform-by-platform setup, including ARM64 |
| [ARM_OPTIMIZATION.md](docs/ARM_OPTIMIZATION.md) | `llama.cpp` build flags and performance tuning per ARM platform |
| [SECURITY.md](docs/SECURITY.md) | Threat model, privacy guarantees, responsible disclosure |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Dev environment, coding standards, PR process |
| [ROADMAP.md](ROADMAP.md) | Planned work |

## Privacy guarantee

No telemetry. No analytics. No internet access required after the one-time model download. No cloud calls. No hidden requests. Every request EdgeGuard's backend or frontend makes stays on `127.0.0.1`. You can verify this yourself -- the entire codebase is open source, and [SECURITY.md](docs/SECURITY.md) documents exactly where every network boundary is (or, rather, isn't).

## License

MIT -- see [LICENSE](LICENSE).
