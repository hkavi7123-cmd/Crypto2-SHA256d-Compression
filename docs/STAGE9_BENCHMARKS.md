# STAGE 9 — COMPREHENSIVE BENCHMARK LEDGER

## 1. Strict Performance Separation Mandate

Per the Stage 9 specification:
> "No simulations. Any performance claim must come from actual execution. Report separately:
> - fundamental operation reduction
> - algorithmic complexity
> - software runtime
> - hardware throughput
> Never combine these into one 'speedup' number."

This document provides the itemized benchmark ledger for all tested routes and baselines on the host hardware (Intel Core i7-11800H @ 2.30 GHz, 8 Physical Cores, 16 Logical Processors, Windows 11).

---

## 2. Route-by-Route Performance Ledger

| Route | Tested Representation | Baseline Cost | Optimized Cost | Fundamental Algorithmic Gain | Measured Software Runtime / Throughput | Memory Footprint | Exactness (FP/FN) | Status & Milestone Evaluation |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Route A** | Exact Nonce Predicate OBDD | 3,540 ops | $\infty$ (Explosion) | **0.0000×** | Slower than CPU | > 150,000 nodes (> 50 MB) | FP=0, FN=0 | **KILLED** (Failed 2× milestone) |
| **Route B** | Nonce-Domain Interval Partitioning | 3,540 ops | $3,540 + 480 \cdot 2^{-k}$ | **0.9313× .. 0.9999×** | Net slowdown | Minimal (< 1 KB) | FP=0, FN=0 | **KILLED** (Failed 2× milestone) |
| **Route C** | Progressive Bit Search Tree | 3,540 ops | $3,540 + 150$ | **0.0000×** | Net slowdown | Tree stack (< 1 MB) | FP=0, FN=0 | **KILLED** (Failed 2× milestone) |
| **Route D** | Exact Z3 BitVec SMT Solver | 3,540 ops | $\gg 10^7$ ops | **0.0000×** | 427 cands/s (at R10) vs 17.86M/s native | > 100,000 clauses (> 20 MB) | FP=0, FN=0 | **KILLED** (Failed 2× milestone) |
| **Route E** | Multi-Nonce Batch Progression | 3,540 ops | 3,458 ops | **1.0233×** (asymptote 1.0237×) | 896,302 cands/s (Python) | Minimal (< 1 KB) | FP=0, FN=0 | **KILLED** (Failed 2× milestone) |
| **Route F** | Target Bits Backward Algebra | 3,540 ops | 3,540 ops | **1.0000×** | Unchanged | Zero overhead | FP=0, FN=0 | **KILLED** (Failed 2× milestone) |
| **Route G** | Second Hash State Grouping | 3,540 ops | 3,540 ops | **1.000000×** | Net slowdown | 3.12 MB trie | FP=0, FN=0 | **KILLED** (Failed 2× milestone) |
| **Route H** | Hardness / Complexity Analysis | N/A | N/A | **N/A** | Analytical Proofs | N/A | Proven | **ESTABLISHED** (5 Theorems) |

---

## 3. Comparison Against Immutable Baselines

### Baseline Definitions
- **Baseline A (Trusted Scalar SHA-256d)**: 5,144 operations/candidate (1.454 Mnonces/s single-threaded).
- **Baseline B (DRDP Associative Adder Pipeline)**: 3,856 operations/candidate ($1.3340\times$ vs Baseline A).
- **Baseline C (Stage 8 Validated Pipeline)**: 3,540 operations/candidate ($1.0893\times$ fundamental gain vs Baseline B; $1.4531\times$ vs Baseline A; 17.861 Mnonces/s software throughput; 167.086 Mnonces/s hardware SHA-NI 8-core throughput).

### Stage 9 Comparison Table

| Metric Category | Baseline C (Stage 8 Validated) | Stage 9 Best Measured | Ratio / Improvement | Scientific Conclusion |
| :--- | :---: | :---: | :---: | :--- |
| **Fundamental Algorithmic Work** | **3,540 ops** | 3,458 ops (Route E batch) | **1.0237×** | Route E achieves a minor marginal batch saving ($1.0237\times$), but fails all Stage 9 milestone targets ($10\times, 100\times, 1000\times$). Baseline 3,540 ops remains standard. |
| **Software Throughput (Single Core)** | **17.861 Mnonces/s** | 17.861 Mnonces/s | **1.0000×** | No Stage 9 symbolic or solver method exceeded native C scanner loop. |
| **Hardware Throughput (SHA-NI + 8 Cores)** | **167.086 Mnonces/s** | 167.086 Mnonces/s | **1.0000×** | Native hardware execution remains maximal; exact SMT/OBDD methods are $10^3\times \to 10^5\times$ slower. |
| **Target 10× Milestone** | Gap: $9.18\times$ | Gap: $9.18\times$ | **NOT ACHIEVED** | No tested representation achieved $10\times$. |
| **Target 100× Milestone** | Gap: $91.80\times$ | Gap: $91.80\times$ | **NOT ACHIEVED** | No tested representation achieved $100\times$. |
| **Target 1000× Milestone** | Gap: $917.97\times$ | Gap: $917.97\times$ | **NOT ACHIEVED** | No tested representation achieved $1000\times$. |

---

## 4. Hardware Independence Verification

All reported fundamental algorithmic gains ($1.0893\times$ Baseline C, $1.0237\times$ Route E) represent **pure mathematical operation reductions** in arithmetic instructions ($\text{AND}, \text{XOR}, \text{ADD}, \text{ROTR}$), completely independent of:
- Clock frequency
- Cache sizes
- SIMD / AVX2 / SHA-NI instructions
- Compiler optimization flags
- Thread parallelism

Hardware acceleration ($114.91\times$) is reported strictly as a distinct hardware engineering measurement.
