# Installation

## Prerequisites

- Python 3.12+
- Node.js 20+
- A C/C++ toolchain capable of building `llama-cpp-python` from source (CMake, a C compiler)
- ~2GB free disk space for the quantized Gemma 2B GGUF model

Platform-specific `llama.cpp` acceleration flags are covered in [ARM_OPTIMIZATION.md](ARM_OPTIMIZATION.md); this page covers the common path.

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

`requirements.txt` installs `llama-cpp-python` from PyPI's prebuilt wheels by default. If you want an ARM64-tuned build (Metal / Accelerate / NEON+OpenBLAS), see [ARM_OPTIMIZATION.md](ARM_OPTIMIZATION.md) before this step -- it replaces this install with a `CMAKE_ARGS`-flagged rebuild.

### Download the model

```bash
python scripts/download_model.py
```

This fetches `gemma-2b-it-q4_k_m.gguf` into `backend/models/`. The script verifies the download checksum and will not overwrite an existing valid model file. If you'd rather supply your own GGUF (a different quantization level, or a different instruction-tuned model entirely), place it in `backend/models/` and point `EDGEGUARD_MODEL_PATH` at it in `backend/.env`.

### Configure

```bash
cp .env.example .env
```

Review `.env` -- in particular `EDGEGUARD_MODEL_PATH`, `EDGEGUARD_LLM_THREADS` (defaults to CPU core count), and `EDGEGUARD_DB_PATH`.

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

The suite runs without `llama-cpp-python`, OpenCV, or Tesseract installed (heavy dependencies are lazily imported and mocked in tests), but installing them lets you exercise the real pipeline manually.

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
docker compose exec backend python scripts/download_model.py
```

This builds both images and starts backend on `:8000` and frontend on `:3000`, both published only to `127.0.0.1` on the host -- not reachable from the network. The model and SQLite history live in named volumes (`backend-models`, `backend-data`) so they persist across `docker compose down`/`up` cycles; only `docker compose down -v` removes them. See `docker-compose.yml` at the repo root.

## Troubleshooting

- **`ImportError: llama_cpp` on startup** -- expected if you haven't installed it; the API still starts, but `/detect/*` LLM verification and continuous monitoring will fall back to heuristic-only mode. Install `llama-cpp-python` to enable it.
- **OCR returns empty text** -- confirm the Tesseract binary is installed and on `PATH` (`tesseract --version`), not just the `pytesseract` pip package.
- **Slow first response** -- the first LLM call after startup pays a model-warmup cost (see `EDGEGUARD_WARMUP_ON_START` in `.env`); subsequent calls are much faster.
- **WebSocket shows "disconnected" in the UI** -- check `NEXT_PUBLIC_WS_URL` in `frontend/.env.local` matches the backend's actual host/port, and that no browser extension is blocking `ws://127.0.0.1`.
