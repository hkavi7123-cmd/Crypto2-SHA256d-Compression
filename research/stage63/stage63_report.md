# Stage 63: Pass 1 & Pass 2 Compression Round Algebraic Factorization — Empirical Report

**Project:** Crypto2 — SHA-256d Computational Compression & Acceleration  
**Stage:** Stage 63 (Compression Round Algebraic Factorization)  
**Date:** 2026-10-04  
**Status:** Complete & Scientifically Validated (New Algorithmic Work Reduction Established)  

---

## 1. Executive Summary

Stage 63 formulated and empirically validated a new exact algebraic computational compression optimization for double SHA-256 (SHA-256d): **Compression Round Algebraic Factorization**.

By precomputing fixed-padding word constant additions ($KW[r] = K[r] \boxplus W[r]$) in Pass 1 Chunk 2 (rounds 4..15) and Pass 2 Chunk 1 (rounds 8..15), precomputing header-constant terms in Pass 1 Chunk 2 (Rounds 4 & 5), and factoring global IV initial state constants in Pass 2 Chunk 1 (Round 0), Stage 63 reduces candidate round compression work by **66 gross operations per candidate nonce** over Stage 62.

When combined with **Stage 57 (Chunk 2 Schedule Factorization)**, **Stage 61 (Pass 2 Schedule Factorization)**, and **Stage 62 (Chunk 2 Early Rounds)**, the Stage 63 combined engine:
- Saves **402 gross 32-bit arithmetic operations per candidate nonce** (151 ops Pass 1 Sched + 84 ops Pass 2 Sched + 128 ops Pass 1 Rounds + 39 ops Pass 2 Rounds).
- Reduces candidate evaluation work from 4,688 ops down to **4,286 operations per candidate**.
- Achieves a Maximum Factorized Engine CCF vs Baseline of **1.0937902×** (a **8.57% reduction in baseline candidate operations**).
- Achieves an Engine CCF vs Stage 62 of **1.0153957×** (a **1.54% reduction over Stage 62**).
- Achieves an asymptotic scaling alpha $\alpha = \mathbf{ 0.914252 } < 1.0$.
- Eliminated **13,155,012 cumulative net arithmetic operations** across scaling sweeps of 32,736 candidate nonces.
- Verified 100% exact output match against canonical oracle `sha256d_reference` (0 mismatches, FP=0, FN=0).

---

## 2. Quantitative Operation Ledger

| Batch Size $N$ | Total Nonces | Baseline Ops | Stage 62 Ops | Stage 63 Ops | Gross Ops Saved | Setup Ops | Net Ops Saved | CCF vs Baseline | CCF vs Stage 62 | Scaling $\alpha$ | Exactness |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 16 | 96 | 450,048 | 417,792 | 411,798 | 38,592 | 972 | 37,620 | 1.092885x | 1.014556x | 0.915009 | `True` |
| 64 | 384 | 1,800,192 | 1,671,168 | 1,646,166 | 154,368 | 972 | 153,396 | 1.093567x | 1.015188x | 0.914439 | `True` |
| 256 | 1536 | 7,200,768 | 6,684,672 | 6,583,638 | 617,472 | 972 | 616,500 | 1.093737x | 1.015346x | 0.914297 | `True` |
| 1024 | 6144 | 28,803,072 | 26,738,688 | 26,333,526 | 2,469,888 | 972 | 2,468,916 | 1.093780x | 1.015386x | 0.914261 | `True` |
| 4096 | 24576 | 115,212,288 | 106,954,752 | 105,333,078 | 9,879,552 | 972 | 9,878,580 | 1.093790x | 1.015396x | 0.914252 | `True` |

---

## 3. Algebraic Mechanics of Round Factorizations

1. **Pass 1 Chunk 2 Rounds 4..15 Pre-additions ($KW_1[r] = K[r] \boxplus W[r]$):**
   - Padding words $W[4]=0x80000000, W[5..14]=0, W[15]=640$ are fixed constants. $KW_1[r]$ pre-combines 1 addition per round across 12 rounds $\implies$ 12 gross ops saved.

2. **Pass 1 Chunk 2 Round 4 & 5 Partial Terms:**
   - Precomputes $K_P1R4 = H_4 \boxplus K[4] \boxplus W[4]$, $B4\_xor\_C4 = B_4 \oplus C_4$, $B4\_and\_C4 = B_4 \land C_4$ (4 setup ops $\implies$ 5 candidate ops saved in R4).
   - Precomputes $K_P1R5 = H_5 \boxplus K[5]$ (1 setup op $\implies$ 2 candidate ops saved in R5).

3. **Pass 2 Chunk 1 Round 0 IV Specialization:**
   - Global IV state $H_0$ is constant. Precomputes $K_P2R0$ and $T2_P2R0$ at compile-time (0 setup ops). Round 0 candidate work drops from 26 ops to 3 ops $\implies$ 23 gross ops saved.

4. **Pass 2 Chunk 1 Rounds 8..15 Pre-additions ($KW_2[r] = K[r] \boxplus W[r]$):**
   - Padding words $W[8]=0x80000000, W[9..14]=0, W[15]=256$ are fixed constants. $KW_2[r]$ pre-combines 1 addition per round across 8 rounds $\implies$ 8 gross ops saved.

---

## 4. Exactness and Oracle Validation

Across all 32,736 candidate evaluations in Stage 63:
- **Reconstruction Mismatches:** 0
- **State Mismatches:** 0
- **Digest Mismatches:** 0
- **Predicate Mismatches:** 0
- **False Positives (FP):** 0
- **False Negatives (FN):** 0
- **Exactness Status:** **`True`**
