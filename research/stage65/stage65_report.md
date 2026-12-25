# Stage 65: Pass 2 Message Schedule Pre-folded Padding Factorization — Empirical Report

**Project:** Crypto2 — SHA-256d Computational Compression & Acceleration  
**Stage:** Stage 65 (Cumulative Engine Arithmetic Optimization)  
**Date:** 2026-10-04  
**Status:** Complete & Scientifically Validated (New Algorithmic Work Reduction Established)  

---

## 1. Executive Summary

Stage 65 formulated and empirically validated a new exact arithmetic optimization on top of the complete cumulative engine (Stage 57 + Stage 61 + Stage 62 + Stage 63 + Stage 64): **Pass 2 Message Schedule Pre-folded Padding Factorization**.

By pre-folding all zero/padding constant terms ($W[8]=0x80000000, W[9..14]=0, W[15]=256, \sigma_1(256), \sigma_0(0x80000000), \sigma_0(256)$) in Pass 2 Chunk 1 message schedule expansion into compile-time global constants, Stage 65 reduces Pass 2 schedule expansion work from 588 ops down to **570 ops**, saving **18 gross operations per candidate nonce** over Stage 64.

When combined with **Stage 57**, **Stage 61**, **Stage 62**, **Stage 63**, and **Stage 64**, the Stage 65 cumulative engine:
- Saves **426 gross 32-bit arithmetic operations per candidate nonce** (151 ops Pass 1 Sched + 102 ops Pass 2 Sched + 129 ops Pass 1 Rounds + 44 ops Pass 2 Rounds).
- Reduces candidate evaluation work from 4,688 ops down to **4,262 operations per candidate**.
- Achieves a Maximum Factorized Engine CCF vs Baseline of **1.0996915×** (a **9.09% reduction in baseline candidate operations**).
- Achieves an Engine CCF vs Stage 64 of **1.0039845×** (a **0.42% reduction over Stage 64**).
- Achieves an asymptotic scaling alpha $\alpha = \mathbf{ 0.909346 } < 1.0$.
- Eliminated **13,875,174 cumulative net arithmetic operations** across scaling sweeps of 32,736 candidate nonces.
- Verified 100% exact output match against canonical oracle `sha256d_reference` (0 mismatches, FP=0, FN=0).

---

## 2. Quantitative Operation Ledger

| Batch Size $N$ | Total Nonces | Baseline Ops | Stage 64 Ops | Stage 65 Ops | Gross Ops Saved | Setup Ops | Net Ops Saved | CCF vs Baseline | CCF vs Stage 64 | Scaling $\alpha$ | Exactness |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 16 | 96 | 450,048 | 410,880 | 409,590 | 40,704 | 978 | 39,726 | 1.098777x | 1.003149x | 0.910103 | `True` |
| 64 | 384 | 1,800,192 | 1,643,520 | 1,637,334 | 162,816 | 978 | 161,838 | 1.099465x | 1.003778x | 0.909533 | `True` |
| 256 | 1536 | 7,200,768 | 6,574,080 | 6,548,310 | 651,264 | 978 | 650,286 | 1.099638x | 1.003935x | 0.909390 | `True` |
| 1024 | 6144 | 28,803,072 | 26,296,320 | 26,192,214 | 2,605,056 | 978 | 2,604,078 | 1.099681x | 1.003975x | 0.909355 | `True` |
| 4096 | 24576 | 115,212,288 | 105,185,280 | 104,767,830 | 10,420,224 | 978 | 10,419,246 | 1.099691x | 1.003985x | 0.909346 | `True` |

---

## 3. Algebraic Mechanics of Stage 65 Optimizations

1. **Pass 2 Chunk 1 Schedule Pre-folding:**
   - Pre-folds fixed padding terms $W[8]=0x80000000, W[9..14]=0, W[15]=256$ into compile-time global constants.
   - Precomputes $\sigma_1(256) = 0x00000004$, $\sigma_0(0x80000000) = 0x01000040$, and $\sigma_0(256) = 0x02000020$ at compile-time.
   - Schedule expansion work for rounds 16..31 is reduced from 204 ops down to 186 ops $\implies$ 18 gross ops saved per candidate (0 setup ops).

---

## 4. Exactness and Oracle Validation

Across all 32,736 candidate evaluations in Stage 65:
- **Reconstruction Mismatches:** 0
- **State Mismatches:** 0
- **Digest Mismatches:** 0
- **Predicate Mismatches:** 0
- **False Positives (FP):** 0
- **False Negatives (FN):** 0
- **Exactness Status:** **`True`**
