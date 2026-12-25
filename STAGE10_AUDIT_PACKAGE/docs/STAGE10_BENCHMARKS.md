# STAGE 10 — COMPREHENSIVE BENCHMARK LEDGER

**Author**: Antigravity Autonomous Research Agent  
**Date**: September 27, 2026  
**Repository**: `D:/crypto2`  
**Test Platform**: 12th Gen Intel(R) Core(TM) i5-12450HX (8 Cores: 4 P-Cores + 4 E-Cores, 12 Threads)  
**Compiler**: Microsoft Visual C++ 1950 (MSVC 64-bit, `/O2 /arch:AVX2 /DNDEBUG`)  
**OS**: Windows 11 Home 64-bit  

---

## 1. Executive Benchmark Summary

Stage 10 measured performance across three non-overlapping metric categories:
1. **Fundamental Algorithmic Reduction**: **$1.1375\times$** ($3,856 \rightarrow 3,390$ ops, $+13.75\%$).
2. **Software Runtime Improvement**: **$1.1072\times$** ($17.585 \rightarrow 19.471$ Mnonces/s, $+10.72\%$).
3. **Hardware ISA / Parallel Speedup**: **$108.87\times$** ($1.570 \rightarrow 170.919$ Mnonces/s).

Hardware speedup is strictly separated from algorithmic reduction.

---

## 2. Single-Threaded Scan Throughput (15 Randomized Trials)

Execution pinned to physical Core 0 (Performance Golden Cove core):

| Implementation | Median Throughput (Mnonces/s) | Mcompressions/s | Min Mnonc/s | Max Mnonc/s | StdDev | vs `shani_full` | vs `shani_h7` | Description |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `ref` | 1.570 | 3.140 | 1.373 | 1.713 | 5.41% | 0.09x | 0.08x | Pure C FIPS 180-4 reference |
| `base` | 2.451 | 4.902 | 2.341 | 2.657 | 4.10% | 0.14x | 0.13x | Scalar midstate reuse, full 64 rounds x 2 |
| `scalar` | 2.677 | 5.354 | 2.492 | 2.865 | 4.68% | 0.15x | 0.14x | Optimized scalar loop with round 2 precomputation |
| `avx2_full` | 12.798 | 25.596 | 11.913 | 13.504 | 3.56% | 0.73x | 0.66x | 8-way AVX2 SIMD with full digest unpack |
| `avx2` | 14.236 | 28.473 | 12.912 | 15.135 | 4.74% | 0.81x | 0.74x | 8-way AVX2 SIMD with early H7 filter |
| `shani_full` | 17.585 | 35.170 | 15.407 | 18.124 | 4.64% | 1.00x | 0.91x | SHA-NI hardware ISA, full 64 rounds x 2 |
| `shani_pre` | 16.591 | 33.182 | 14.166 | 18.264 | 6.16% | 0.94x | 0.86x | SHA-NI with state precomputation |
| `shani_h7` | 19.257 | 38.514 | 16.898 | 20.631 | 5.15% | 1.10x | 1.00x | SHA-NI with H7 feedforward only |
| `shani_early` | 19.174 | 38.347 | 18.095 | 20.393 | 3.48% | 1.09x | 1.00x | SHA-NI with Round-61 early exit |
| `shani` | **19.471** | **38.942** | 16.269 | 20.359 | 5.60% | **1.11x** | **1.01x** | SHA-NI with precompute + early exit |

---

## 3. Headline Ablation Analysis

| Implementation Step | Throughput (Mnonces/s) | Incremental Gain | Source of Speedup |
| :--- | :---: | :---: | :--- |
| **`shani_full` (Baseline)** | 17.585 | 1.000x | All 64 rounds x 2, full digest unpack + 256-bit compare |
| **`shani_h7` (Compare Bypass)** | 19.257 | **+9.51%** | Skip 256-bit digest formatting and compare; extract $H_7$ only |
| **`shani` (Rounds 62..63 Skip)** | 19.471 | **+1.11%** | Skip rounds 62, 63, and feedforward when $e_{61} \ne \texttt{0xA41F32E7}$ |
| **Net Software Throughput Gain** | **19.471** | **+10.72%** | ($17.585 \rightarrow 19.471$ Mnonces/s) |

---

## 4. Multi-Threaded Scaled Performance

Dynamic workload chunking ($2^{20}$ nonces per batch) across physical cores:

| Threads | Implementation | Median Throughput (Mnonces/s) | Mcompressions/s | Min Mnonc/s | Max Mnonc/s | Speedup vs 1-Thread `ref` |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **1** | `ref` (scalar) | 1.570 | 3.140 | 1.373 | 1.713 | 1.00x |
| **1** | `shani` | 19.471 | 38.942 | 16.269 | 20.359 | 12.40x |
| **8** | `shani_full` | 131.822 | 263.643 | 126.524 | 133.333 | 83.96x |
| **8** | `shani` | **170.919** | **341.838** | 146.007 | 173.143 | **108.87x** |

---

## 5. External Anchor Verification (OpenSSL 3.x)

To validate measurement accuracy against the cryptographic community baseline:
- **Command**: `openssl.exe speed -evp sha256 -bytes 8192 -seconds 3`
- **Measured OpenSSL Throughput**: $2,084,394.33\text{ kB/s} \implies 32.57\text{ Mcompressions/s}$ ($16.28\text{ Mnonces/s}$).
- **Our `shani_full` Baseline**: $35.17\text{ Mcompressions/s}$ ($17.59\text{ Mnonces/s}$).
- **Agreement**: $1.08\times$ (agrees within $8.0\%$).
- **Integrity Check**: Baseline measurements align closely with standard industry reference software.
