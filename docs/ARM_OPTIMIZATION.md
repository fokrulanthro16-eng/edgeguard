# ARM64 Optimization

EdgeGuard's inference cost is dominated by `llama.cpp` (via `llama-cpp-python`). Getting good throughput on ARM64 is almost entirely about building `llama.cpp` against the right acceleration backend for the specific chip -- the default PyPI wheel is a generic, unaccelerated build.

General principle: uninstall the generic wheel and rebuild from source with `CMAKE_ARGS` set for your platform, *before* running `pip install -r requirements.txt`, or `pip install --force-reinstall --no-cache-dir llama-cpp-python` after.

## Apple Silicon (M1/M2/M3/M4)

Use the Metal backend -- offloads matrix multiplication to the GPU.

```bash
CMAKE_ARGS="-DGGML_METAL=on" pip install --force-reinstall --no-cache-dir llama-cpp-python
```

In `.env`, set `EDGEGUARD_LLM_GPU_LAYERS=-1` to offload all layers to the GPU (Gemma 2B at Q4_K_M comfortably fits in unified memory on 8GB+ Macs). Metal is the single biggest lever here -- expect 3-5x throughput over CPU-only.

Accelerate (Apple's BLAS) is used automatically alongside Metal for the remaining CPU-side ops; no extra flag needed.

## Snapdragon X Elite (Windows on ARM)

No mature GPU backend yet in mainline `llama.cpp` for Adreno on Windows, so the win comes from NEON + OpenBLAS on the CPU path:

```bash
CMAKE_ARGS="-DGGML_BLAS=on -DGGML_BLAS_VENDOR=OpenBLAS" pip install --force-reinstall --no-cache-dir llama-cpp-python
```

Requires OpenBLAS built for ARM64 available to the linker (`vcpkg install openblas:arm64-windows` is the simplest path on Windows). Set `EDGEGUARD_LLM_THREADS` to the number of performance cores (not total cores -- X Elite's efficiency cores add little to matmul-bound workloads).

## Raspberry Pi 5

The Cortex-A76 in the Pi 5 has no matrix-multiply GPU path worth using through `llama.cpp`; NEON dot-product intrinsics on CPU are what matter, and they're compiled in by default on ARMv8.2+ targets. What actually matters here is memory:

```bash
CMAKE_ARGS="-DGGML_NATIVE=on" pip install --force-reinstall --no-cache-dir llama-cpp-python
```

- Use the smallest viable quantization (`Q4_K_M`, ~1.6GB for Gemma 2B) -- the Pi 5's 4-8GB RAM is the binding constraint, not compute.
- Set `EDGEGUARD_LLM_THREADS=4` (all cores) and `EDGEGUARD_LLM_MMAP=true` (default) so the model is memory-mapped rather than fully copied into the process's resident set.
- Consider raising `monitor_interval_ms` to 1000-1500ms in settings; a Pi 5 will not sustain 500ms-cadence heuristic+LLM verification under sustained load.

## NVIDIA Jetson (Orin / Xavier)

Build against CUDA:

```bash
CMAKE_ARGS="-DGGML_CUDA=on" pip install --force-reinstall --no-cache-dir llama-cpp-python
```

Requires JetPack's CUDA toolkit already installed and on `PATH`. Set `EDGEGUARD_LLM_GPU_LAYERS=-1`. Jetson's shared CPU/GPU memory means there's no PCIe copy penalty, so full GPU offload is close to free.

## Ampere Altra / other server ARM64

These are CPU-only, many-core (32-192+ core) parts with no relevant GPU path. The win is thread count and NUMA awareness:

```bash
CMAKE_ARGS="-DGGML_NATIVE=on -DGGML_OPENMP=on" pip install --force-reinstall --no-cache-dir llama-cpp-python
```

- Set `EDGEGUARD_LLM_THREADS` to the physical core count of a single NUMA node, not the whole-machine total -- crossing NUMA nodes for a single inference call adds latency that outweighs the extra threads.
- If running multiple EdgeGuard instances (e.g. one per user session on a shared box), pin each to a NUMA node with `numactl --cpunodebind=N --membind=N` rather than dividing one instance's threads across all nodes.

## Cross-cutting tuning knobs (all platforms)

These live in `backend/.env` and are read by `app/infra/llama_engine.py`:

| Variable | Effect |
|---|---|
| `EDGEGUARD_LLM_THREADS` | Thread count passed to `llama.cpp`'s `n_threads`. Defaults to `os.cpu_count()`. |
| `EDGEGUARD_LLM_GPU_LAYERS` | Layers offloaded to GPU (`-1` = all, `0` = CPU-only). |
| `EDGEGUARD_LLM_MMAP` | Memory-map the GGUF file instead of loading fully into RAM. Leave `true` unless you're on a filesystem where mmap is unreliable (some network mounts). |
| `EDGEGUARD_LLM_CONTEXT_SIZE` | Context window in tokens. Smaller = faster + less memory; EdgeGuard's prompts are short, so 2048 is plenty. |
| `EDGEGUARD_WARMUP_ON_START` | Runs one throwaway inference at startup so the first real request isn't the one paying model/KV-cache warmup cost. |
| `EDGEGUARD_LLM_BATCH_SIZE` | Prompt-processing batch size (`n_batch`). Higher values speed up prompt ingestion at the cost of more memory; lower it on memory-constrained boards like the Pi 5. |

## Measuring what you changed

`GET /system` reports `tokens_per_second`, measured from the most recent inference call. Change one flag at a time, restart, run a few `/detect/text` calls, and compare before assuming a flag helped -- accelerator support in `llama.cpp` varies by version, and a flag that does nothing on your build will silently no-op rather than error.
