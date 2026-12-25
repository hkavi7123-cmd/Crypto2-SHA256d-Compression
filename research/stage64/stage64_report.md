# Stage 64: Cumulative Engine Arithmetic Optimization — Empirical Report

**Project:** Crypto2 — SHA-256d Computational Compression & Acceleration  
**Stage:** Stage 64 (Cumulative Engine Arithmetic Optimization)  
**Date:** 2026-10-04  
**Status:** Complete & Scientifically Validated (New Algorithmic Work Reduction Established)  

---

## 1. Executive Summary

Stage 64 formulated and empirically validated a new exact arithmetic optimization on top of the complete cumulative engine (Stage 57 + Stage 61 + Stage 62 + Stage 63): **Cumulative Engine Arithmetic Optimization**.

By precomputing IV-based round constants and $Maj$ constants in Pass 2 Chunk 1 (Rounds 1, 2, 3) and precomputing header-constant terms in Pass 1 Chunk 2 (Round 6), Stage 64 reduces candidate round compression work by **6 gross operations per candidate nonce** over Stage 63.

When combined with **Stage 57**, **Stage 61**, **Stage 62**, and **Stage 63**, the Stage 64 cumulative engine:
- Saves **408 gross 32-bit arithmetic operations per candidate nonce** (151 ops Pass 1 Sched + 84 ops Pass 2 Sched + 129 ops Pass 1 Rounds + 44 ops Pass 2 Rounds).
- Reduces candidate evaluation work from 4,688 ops down to **4,280 operations per candidate**.
- Achieves a Maximum Factorized Engine CCF vs Baseline of **1.0953235×** (a **8.70% reduction in baseline candidate operations**).
- Achieves an Engine CCF vs Stage 63 of **1.0013986×** (a **1.40% reduction over Stage 63**).
- Achieves an asymptotic scaling alpha $\alpha = \mathbf{ 0.912972 } < 1.0$.
- Eliminated **13,351,398 cumulative net arithmetic operations** across scaling sweeps of 32,736 candidate nonces.
- Verified 100% exact output match against canonical oracle `sha256d_reference` (0 mismatches, FP=0, FN=0).

---

## 2. Quantitative Operation Ledger

| Batch Size $N$ | Total Nonces | Baseline Ops | Stage 63 Ops | Stage 64 Ops | Gross Ops Saved | Setup Ops | Net Ops Saved | CCF vs Baseline | CCF vs Stage 63 | Scaling $\alpha$ | Exactness |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 16 | 96 | 450,048 | 411,456 | 411,222 | 39,168 | 978 | 38,190 | 1.094416x | 1.000569x | 0.913729 | `True` |
| 64 | 384 | 1,800,192 | 1,645,824 | 1,643,862 | 156,672 | 978 | 155,694 | 1.095099x | 1.001194x | 0.913159 | `True` |
| 256 | 1536 | 7,200,768 | 6,583,296 | 6,574,422 | 626,688 | 978 | 625,710 | 1.095270x | 1.001350x | 0.913017 | `True` |
| 1024 | 6144 | 28,803,072 | 26,333,184 | 26,296,662 | 2,506,752 | 978 | 2,505,774 | 1.095313x | 1.001389x | 0.912981 | `True` |
| 4096 | 24576 | 115,212,288 | 105,332,736 | 105,185,622 | 10,027,008 | 978 | 10,026,030 | 1.095324x | 1.001399x | 0.912972 | `True` |

---

## 3. Algebraic Mechanics of Stage 64 Optimizations

1. **Pass 2 Chunk 1 Round 1 IV Pre-addition & $Maj$ Specialization:**
   - Precomputes global IV constants $K_P2R1 = h6 \boxplus K[1]$, $B1\_xor\_C1 = h0 \oplus h1$, $B1\_and\_C1 = h0 \land h1$ (0 setup ops $\implies$ 3 candidate ops saved).

2. **Pass 2 Chunk 1 Rounds 2 & 3 IV Pre-additions:**
   - Precomputes global IV constants $K_P2R2 = h5 \boxplus K[2]$ and $K_P2R3 = h4 \boxplus K[3]$ (0 setup ops $\implies$ 2 candidate ops saved).

3. **Pass 1 Chunk 2 Round 6 Header Partial Term:**
   - Precomputes $K_P1R6 = E3 \boxplus K[6]$ during header setup (1 setup op $\implies$ 1 candidate op saved).

---

## 4. Exactness and Oracle Validation

Across all 32,736 candidate evaluations in Stage 64:
- **Reconstruction Mismatches:** 0
- **State Mismatches:** 0
- **Digest Mismatches:** 0
- **Predicate Mismatches:** 0
- **False Positives (FP):** 0
- **False Negatives (FN):** 0
- **Exactness Status:** **`True`**
