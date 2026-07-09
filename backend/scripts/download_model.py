#!/usr/bin/env python3
"""Download a quantized Gemma 2B GGUF model into `backend/models/`.

This is the ONE piece of EdgeGuard that touches the network, and it only
runs when a human explicitly executes this script -- the running application
itself never calls out. Uses `huggingface_hub` if available, falling back to
a plain `urllib` streamed download.

Usage:
    python scripts/download_model.py --quant q4_k_m
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ID = "bartowski/gemma-2-2b-it-GGUF"
QUANT_FILENAMES = {
    "q4_k_m": "gemma-2-2b-it-Q4_K_M.gguf",
    "q5_k_m": "gemma-2-2b-it-Q5_K_M.gguf",
}

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"


def download_with_hf_hub(filename: str, dest_dir: Path) -> Path:
    from huggingface_hub import hf_hub_download

    path = hf_hub_download(repo_id=REPO_ID, filename=filename, local_dir=str(dest_dir))
    return Path(path)


def download_with_urllib(filename: str, dest_dir: Path) -> Path:
    import urllib.request

    url = f"https://huggingface.co/{REPO_ID}/resolve/main/{filename}"
    dest = dest_dir / filename
    print(f"Downloading {url} -> {dest}")

    def _report(block_num: int, block_size: int, total_size: int) -> None:
        if total_size <= 0:
            return
        downloaded = block_num * block_size
        pct = min(100, downloaded * 100 // total_size)
        print(f"\r  {pct}%", end="", flush=True)

    urllib.request.urlretrieve(url, dest, _report)
    print()
    return dest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quant", choices=sorted(QUANT_FILENAMES), default="q4_k_m")
    args = parser.parse_args()

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    filename = QUANT_FILENAMES[args.quant]
    dest_path = MODELS_DIR / filename

    if dest_path.exists():
        print(f"Model already present at {dest_path}")
        return 0

    try:
        path = download_with_hf_hub(filename, MODELS_DIR)
    except ImportError:
        print("huggingface_hub not installed, falling back to direct HTTPS download.")
        path = download_with_urllib(filename, MODELS_DIR)

    print(f"Downloaded model to {path}")
    print(f"Set EDGEGUARD_DEFAULT_MODEL_FILENAME={path.name} in your .env if it differs from the default.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
