# Project Results

## 1. Authoritative Stage 58 Final Synthesis

Across 58 distinct research stages, the crypto2 project conducted an exhaustive empirical evaluation of SHA-256d computational compression, algebraic factorization, hardware vectorization, and physical energy tuning.

The strongest validated algorithmic compression result achieved in the project is **Stage 57 (Second-Order Message-Schedule Factorization)**.

---

## 2. Key Empirical Findings (Stage 57)

### Operation Savings & Compression Metrics:
* **Strongest Validated Stage**: Stage 57 (Second-Order Message-Schedule Factorization)
* **Gross Operations Saved per Candidate**: **151 arithmetic operations** (out of 672 Chunk 2 schedule ops)
* **Header Setup Overhead Charged**: **57 operations per block header**
* **Net Operations Saved (Single Run, N=512 nonces)**: **77,198 net ops**
* **Cumulative Net Operations Eliminated (Scaling Sweeps, 32,736 nonces)**: **4,941,426 net ops**
* **Maximum Factorized Engine CCF**: **1.033275** (a 3.33% reduction in baseline operations)
* **Asymptotic Scaling Alpha ($\alpha$)**: **0.967797** ($< 1.0$)

### Verification & Exactness Metrics:
* **Total Candidate Evaluations in Scaling Sweeps**: **32,736 nonces**
* **Reconstruction Mismatches**: **0**
* **State Mismatches**: **0**
* **Digest Mismatches**: **0**
* **Predicate Mismatches**: **0**
* **False Positives (FP)**: **0**
* **False Negatives (FN)**: **0**
* **Exactness Status**: **`True`**

---

## 3. Comparison of Baseline and Factorized Stages

| Metric | Baseline SHA-256d | Stage 55/56 (First-Order Factorization) | Stage 57 (Second-Order Factorization) |
|---|---:|---:|---:|
| **Header Setup Ops** | 0 | 28 | **57** |
| **Chunk 2 Schedule Ops / Candidate** | 672 | 644 | **521** |
| **Gross Ops Saved / Candidate** | 0 | 28 | **151** |
| **Net Ops Saved (N=4096, 6 headers)** | 0 | 914,928 | **3,710,634** |
| **Cumulative Net Ops Saved (All Batches)** | 0 | 914,928 | **4,941,426** |
| **Factorized Engine CCF** | 1.000000 | 1.006005 | **1.033275** |
| **Scaling Alpha ($\alpha$)** | 1.000000 | 0.994031 | **0.967797** |
| **Improvement over Stage 56** | 1.0x | 1.0x | **5.39x** |
| **Exactness Status** | Verified | Verified | **Verified** |

---

## 4. Operation Accounting & Baseline Reconciliation

| Model / Stage | Setup Ops | Chunk 2 Sched Ops | Chunk 2 Round Ops | Pass 2 Sched Ops | Pass 2 Round Ops | Total Candidate Ops | Baseline Ops | Net Ops Saved / Cand |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Canonical Baseline** | 0 | 672 | 1,672 | 672 | 1,672 | 4,688 | 4,688 | 0 |
| **Stage 55/56 (First-Order)** | 28 | 644 | 1,672 | 672 | 1,672 | 4,660 | 4,688 | 28 |
| **Stage 57 (Second-Order)** | **57** | **521** | **1,672** | **672** | **1,672** | **4,537** | **4,688** | **151** |

---

## 5. Domain Separation of Outcomes

To maintain rigorous scientific standards, project outcomes are categorized into five non-overlapping domains:

### Category A: Genuine Algorithmic Computational Compression
* **Stage 8/10 (Header Midstate & Padding Specialization)**: Precomputes 64-byte invariant header midstate and constant Hash-2 padding words. Saves 384 ops/candidate ($\text{CCF} = 1.1106$).
* **Stage 47 Part 2 (Early-Exit Feed-Forward Add Skipping)**: Skips 5 unused feed-forward additions per candidate for final state. Saves 5 ops/candidate ($\text{CCF} = 1.000712$).
* **Stage 55/56 (First-Order Message-Schedule Factorization)**: Precomputes header-invariant Chunk 2 schedule words $W[16]$ and $W[17]$ (28 setup ops/header), saving 28 gross ops/candidate ($\text{Max Engine CCF} = 1.006005$, $\alpha = 0.994031$).
* **Stage 57 (Second-Order Message-Schedule Factorization)**: Precomputes first-order $W[16], W[17]$ and second-order constants $K_{18}, K_{19}, K_{31}, K_{32}$ (57 setup ops/header), factorizing schedule words $W[18..32]$ down to 1–7 ops per word. Saves 151 gross ops/candidate ($\text{Max Engine CCF} = 1.033275$, $\alpha = 0.967797$).

### Category B: Energy Efficiency
* **Stages 20–21 (Dataflow & Register Residency)**: Reduces memory bus traffic; platform energy efficiency optimization (0 SHA ops saved).
* **Stages 22–27 (Operating Point Tuning & Core Affinity)**: P/E-core affinity, power isolation, and frequency tuning achieving up to ~80x J/hash package energy floor reduction (platform metrics, 0 SHA ops saved).
* **Stages 30–37 (Sustained Energy Control)**: Sustained whole-package energy optimization reaching 78–80x J/hash reduction.

### Category C: Throughput / Parallelism
* **Stage 12 (FPGA Parallel Engine Proposals)**: Spatial hardware parallelism proposals.
* **Stages 13/14/22/38 (Bitslicing & SIMD Lane Vectorization)**: Multi-lane vector execution across nonces (hardware execution parallelism, 0 SHA ops saved).

### Category D: Memory Optimization
* **Stage 16A (Reversible Quantum Circuit Optimization)**: Sliding-window scheduling achieved 58.51% peak qubit memory reduction and 8.09% T-count reduction for quantum circuit representations.
* **Stages 17–19 (Shared Execution Graphs - HCC/ESEG)**: DAG memory footprint reduction.

### Category E: Representation / Predicate Reduction
* **Stages 1–6, 11, 29, 45, 48, 49, 51–54 (BDD, SAT, ANF, Subspaces, Automata)**: Demonstrated that PoW predicate functions are dense, and symbolic/state-tracking overhead exceeds direct evaluation.
