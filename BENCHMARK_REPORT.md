# Benchmark Report — Crypto2

## Host Environment
- **OS:** Windows 11 (`Windows-11-10.0.26300-SP0`, AMD64)
- **Processor:** `AMD64 Family 25 Model 68 Stepping 1, AuthenticAMD` (16 logical CPUs)
- **Python:** 3.12.10 (`numpy 2.5.4`, `fastapi 0.166.0`, `uvicorn 0.54.0`)
- **C Compilers (`gcc`/`clang`/`cl`):** Not installed on this host
- **Physical Power/Thermal/DVFS/PMC Sensors:** Not accessible (unprivileged host)

## Exact Operation Counts (`OpCounter`, per candidate nonce)
| Engine | `add32` | `xor` | `and` | `not` | `shr` | `rotr` | Total | CCF vs Canonical |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Canonical FIPS 180-4 | 1,200 | 1,280 | 640 | 128 | 192 | 1,152 | **4,592** | 1.0000× |
| Stage 57/61/62/63/64 | 1,092 | 1,183 | 611 | 123 | 162 | 1,062 | **4,233** | 1.0848× (-7.82%) |
| Stage 70 Boolean-Minimized | 1,092 | 1,304 | 367 | 0 | 162 | 1,062 | **3,987** | **1.1517× (-13.18%)** |

One-time per-header setup: **136 primitive ops** (amortized to `0.0332 ops/cand` at `B=4096`).

## Measured Wall-Clock Benchmarks (Latest Run)
- **Vectorized Batch Throughput (Stage 87, NumPy `uint32`):** `1,626 H/s` (`B=16`) up to **`110,737 H/s`** (`B=4096`).
- **Scalar vs Vector Crossover (Stage 89):** Crossover at **`B=8`**; at `B=512`, vectorized is **`45.68×`** faster than instrumented scalar Python (`14.48 ms` vs `661.50 ms`).
- **Multicore Thread Scaling (Stage 88, 4,096 cands):** `1T=106,033 H/s (1.00×)`, `2T=39,047 H/s (0.37×)`, `4T=17,776 H/s (0.17×)`, `8T=9,835 H/s (0.09×)` — Python threading overhead + GIL contention hurt scaling on small 4K batches.
- **Memory Footprint (Stage 91, `tracemalloc`):** Header precomp peak `15.33 KB`; batch peak `27.91 KB` (`B=16`) to `2,499.8 KB` (`B=4096`, `624.95 B/cand`).
- **Alignment & Layout (Stage 92, 4,096 lanes):** 64B-aligned contiguous `0.136 ms`, 4B-misaligned `0.164 ms`, stride-2 non-contiguous `0.164 ms` (`1.20×` slower).
- **Sustained Stability (Stage 97, 10×1,024 hashes):** Window 0 `58,729 H/s`, Window 9 `64,005 H/s` (`+8.98%` drift, 0 mismatches).
- **Energy (J/hash, W):** **NOT MEASURED ON CURRENT HARDWARE.**
