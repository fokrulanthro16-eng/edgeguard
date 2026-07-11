# Installation

## Prerequisites

- Python 3.12+
- Node.js 20+
- Tesseract OCR binary (see step 2) -- no GPU, no C/C++ build toolchain, and no model download of any kind are required. EdgeGuard's detection engine is pure Python (regex + checksum/structural validation + entropy/context scoring).

x86_64 and ARM64 are both fully supported with the same install steps -- see [ARM_OPTIMIZATION.md](ARM_OPTIMIZATION.md) for a short note on why there's nothing architecture-specific left to tune.

## 1. Clone and enter the repo

```bash
git clone https://github.com/your-org/edgeguard.git
cd edgeguard
```

## 2. Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

`requirements.txt` installs FastAPI/Pydantic, the OCR/capture stack (`opencv-python-headless`, `mss`, `pytesseract`, `numpy`, `Pillow`), and `psutil`. Every package has prebuilt wheels for both x86_64 and ARM64 -- no compilation, no C/C++ toolchain needed.

### Configure

```bash
cp .env.example .env
```

Review `.env` -- in particular `EDGEGUARD_OCR_LANGUAGE`, `EDGEGUARD_DEFAULT_MONITOR_INTERVAL_MS`, and the data/log paths.

### Run

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Confirm it's healthy:

```bash
curl http://127.0.0.1:8000/health
```

### Run tests

```bash
python -m pytest -q
```

The suite runs without OpenCV, `mss`, or Tesseract installed (these are lazily imported and mocked in tests), but installing them lets you exercise the real capture/OCR pipeline manually. The detection engine itself (`app/detectors`) has no optional dependencies at all.

For OCR you'll also need the Tesseract binary itself (not just the `pytesseract` Python wrapper):

- macOS: `brew install tesseract`
- Debian/Ubuntu/Raspberry Pi OS: `sudo apt install tesseract-ocr`
- Windows: install from the [UB-Mannheim Tesseract build](https://github.com/UB-Mannheim/tesseract/wiki) and ensure it's on `PATH`

## 3. Frontend setup

```bash
cd ../frontend
npm install
cp .env.example .env.local     # NEXT_PUBLIC_API_URL, NEXT_PUBLIC_WS_URL
npm run dev
```

Open `http://localhost:3000`. The dashboard will show a "disconnected" pill until the backend is running.

### Build for production

```bash
npm run build
npm run start
```

### Frontend tests / checks

```bash
npm run typecheck
npm run lint
npm run test
```

## 4. Docker (both services at once)

```bash
docker compose up --build -d
```

This builds both images and starts backend on `:8000` and frontend on `:3000`, both published only to `127.0.0.1` on the host -- not reachable from the network. The backend image installs `tesseract-ocr` via `apt` (see `backend/Dockerfile`), so OCR works out of the box in the container. SQLite history lives in a named volume (`backend-data`) so it persists across `docker compose down`/`up` cycles; only `docker compose down -v` removes it. See `docker-compose.yml` at the repo root.

## Troubleshooting

- **OCR returns empty text** -- confirm the Tesseract binary is installed and on `PATH` (`tesseract --version`), not just the `pytesseract` pip package. `GET /system` reports `ocr_available: false` if Tesseract isn't reachable.
- **`screen_capture_available` / `camera_available` are `false`** -- these reflect whether `mss` can enumerate a display and whether the webcam is reachable via OpenCV, respectively; headless/CI environments will legitimately report `false` for screen capture.
- **WebSocket shows "disconnected" in the UI** -- check `NEXT_PUBLIC_WS_URL` in `frontend/.env.local` matches the backend's actual host/port, and that no browser extension is blocking `ws://127.0.0.1`.
