#!/usr/bin/env bash
# EdgeGuard ARM64 build helper.
#
# Builds `llama-cpp-python` from source with the correct backend flags for
# the detected ARM platform, since prebuilt wheels are frequently missing or
# suboptimal (no NEON/Accelerate/OpenBLAS flags) on ARM. See
# docs/ARM_OPTIMIZATION.md for the full explanation of each flag.
#
# Usage:
#   ./scripts/setup_arm.sh            # auto-detect platform
#   ./scripts/setup_arm.sh --pi5      # force Raspberry Pi 5 (OpenBLAS + NEON)
#   ./scripts/setup_arm.sh --apple    # force Apple Silicon (Metal + Accelerate)
#   ./scripts/setup_arm.sh --jetson   # force NVIDIA Jetson (CUDA optional, NEON fallback)
#   ./scripts/setup_arm.sh --generic  # generic aarch64 (NEON only, no BLAS)

set -euo pipefail

PLATFORM="auto"
for arg in "$@"; do
  case "$arg" in
    --pi5) PLATFORM="pi5" ;;
    --apple) PLATFORM="apple" ;;
    --jetson) PLATFORM="jetson" ;;
    --snapdragon) PLATFORM="snapdragon" ;;
    --generic) PLATFORM="generic" ;;
  esac
done

if [ "$PLATFORM" = "auto" ]; then
  UNAME_S=$(uname -s)
  UNAME_M=$(uname -m)
  if [ "$UNAME_S" = "Darwin" ] && [ "$UNAME_M" = "arm64" ]; then
    PLATFORM="apple"
  elif [ -f /etc/nv_tegra_release ]; then
    PLATFORM="jetson"
  elif grep -qi "raspberry pi 5" /proc/device-tree/model 2>/dev/null; then
    PLATFORM="pi5"
  else
    PLATFORM="generic"
  fi
fi

echo "==> Detected/selected platform: $PLATFORM"
echo "==> Uninstalling any existing llama-cpp-python build..."
pip uninstall -y llama-cpp-python || true

case "$PLATFORM" in
  apple)
    echo "==> Building llama-cpp-python with Metal + Accelerate (Apple Silicon)"
    CMAKE_ARGS="-DGGML_METAL=on -DGGML_ACCELERATE=on -DGGML_BLAS=on -DGGML_BLAS_VENDOR=Apple" \
      pip install --no-cache-dir --force-reinstall llama-cpp-python
    ;;
  pi5)
    echo "==> Installing OpenBLAS system package (apt) for Raspberry Pi 5"
    sudo apt-get update && sudo apt-get install -y libopenblas-dev cmake build-essential
    echo "==> Building llama-cpp-python with OpenBLAS + NEON"
    CMAKE_ARGS="-DGGML_BLAS=on -DGGML_BLAS_VENDOR=OpenBLAS -DCMAKE_C_FLAGS=-mcpu=native -DCMAKE_CXX_FLAGS=-mcpu=native" \
      pip install --no-cache-dir --force-reinstall llama-cpp-python
    ;;
  jetson)
    echo "==> Building llama-cpp-python for NVIDIA Jetson (CUDA if available, else NEON CPU fallback)"
    if command -v nvcc >/dev/null 2>&1; then
      CMAKE_ARGS="-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=native" \
        pip install --no-cache-dir --force-reinstall llama-cpp-python
    else
      CMAKE_ARGS="-DCMAKE_C_FLAGS=-mcpu=native -DCMAKE_CXX_FLAGS=-mcpu=native" \
        pip install --no-cache-dir --force-reinstall llama-cpp-python
    fi
    ;;
  snapdragon)
    echo "==> Building llama-cpp-python for Snapdragon X Elite (Windows ARM64 / Windows on ARM)"
    echo "    Requires: Visual Studio Build Tools (ARM64 workload) + CMake + a native ARM64 Python."
    CMAKE_ARGS="-DCMAKE_GENERATOR_PLATFORM=ARM64 -DCMAKE_C_FLAGS=/arch:armv8.6 -DCMAKE_CXX_FLAGS=/arch:armv8.6" \
      pip install --no-cache-dir --force-reinstall llama-cpp-python
    ;;
  generic|*)
    echo "==> Building llama-cpp-python with generic NEON optimizations"
    CMAKE_ARGS="-DCMAKE_C_FLAGS=-mcpu=native -DCMAKE_CXX_FLAGS=-mcpu=native" \
      pip install --no-cache-dir --force-reinstall llama-cpp-python
    ;;
esac

echo "==> Installing Tesseract OCR engine (if not already present)..."
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get install -y tesseract-ocr
elif command -v brew >/dev/null 2>&1; then
  brew install tesseract
else
  echo "    Please install Tesseract OCR manually for your platform."
fi

echo "==> Done. Verify with: python -c 'from llama_cpp import Llama; print(\"OK\")'"
