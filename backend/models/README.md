# Model Directory

Place your GGUF model file here, e.g.:

```
models/gemma-2b-it-q4_k_m.gguf
```

EdgeGuard does not download models automatically (no network calls happen
without explicit user action). Use `scripts/download_model.py` to fetch a
quantized Gemma 2B GGUF build from Hugging Face into this directory, or copy
one in manually.

Recommended quantizations:

| File suffix | Size (approx) | Use case |
|---|---|---|
| `q4_k_m` | ~1.6 GB | Best balance for most ARM devices (default) |
| `q5_k_m` | ~1.8 GB | Slightly higher quality, still fast on 8GB+ RAM devices |

This directory is git-ignored except for this README -- model binaries should
never be committed to the repository.
