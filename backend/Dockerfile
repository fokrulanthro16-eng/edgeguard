# EdgeGuard backend image. Multi-arch: builds natively on both amd64 and
# arm64 (Apple Silicon, Ampere, Raspberry Pi OS 64-bit) via `docker buildx`.
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        cmake \
        tesseract-ocr \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# On ARM64, CMAKE_ARGS enables NEON via -mcpu=native automatically detected by
# the compiler target; override at build time with --build-arg for a specific
# BLAS backend (see docs/ARM_OPTIMIZATION.md).
ARG CMAKE_ARGS=""
ENV CMAKE_ARGS=${CMAKE_ARGS}

RUN pip install -r requirements.txt

COPY app ./app
COPY scripts ./scripts

RUN mkdir -p /app/models /app/data

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
