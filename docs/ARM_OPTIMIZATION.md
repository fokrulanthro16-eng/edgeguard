# ARM64 Notes

EdgeGuard's detection engine (`app/detectors`) is pure Python: compiled regex, checksum/structural validators (Luhn, IBAN mod-97, JWT structural decode, IPv4 octet-range checks), and simple arithmetic (Shannon entropy, keyword-proximity scoring). None of this has architecture-specific code paths, native extensions to build, or quantization levels to choose -- there is no model, so there is nothing to tune per chip.

The only dependencies with native components are `opencv-python-headless`, `mss`, `pytesseract` (a thin wrapper around the separately-installed Tesseract binary), and `numpy`/`Pillow`. All of them ship prebuilt wheels for `aarch64`/`arm64` on PyPI, so `pip install -r requirements.txt` on Apple Silicon, Raspberry Pi OS 64-bit, AWS Graviton, or any other ARM64 host installs the same way it does on x86_64 -- no `CMAKE_ARGS`, no source builds, no accelerator-specific flags.

Practical ARM64 considerations that remain:

- **Tesseract binary**: install it via your platform's package manager (`apt install tesseract-ocr`, `brew install tesseract`, etc.) -- see [INSTALL.md](INSTALL.md). Tesseract itself has had ARM64 builds for years; there's no special handling needed.
- **Capture cadence on constrained boards**: on something like a Raspberry Pi, OCR is the slowest step in the pipeline (not detection). If screen captures start queuing up, raise `monitor_interval_ms` in Settings rather than looking for a detection-side knob -- the regex/heuristic scan itself is not the bottleneck at any realistic text volume.
- **Docker**: `backend/Dockerfile` is a single multi-arch image (`python:3.12-slim` base) that builds natively on both `amd64` and `arm64` via `docker buildx` -- no per-architecture Dockerfile branching required.

For general setup steps, see [INSTALL.md](INSTALL.md).
