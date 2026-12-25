# Stage 61: Pass 2 Message-Schedule Factorization — Empirical Report

**Project:** Crypto2 — SHA-256d Computational Compression & Acceleration  
**Stage:** Stage 61 (Pass 2 Message-Schedule Factorization)  
**Date:** 2026-10-04  
**Status:** Complete & Scientifically Validated (New Algorithmic Work Reduction Established)  

---

## 1. Executive Summary

Stage 61 formulated and empirically validated a new exact algorithmic computational compression hypothesis for double SHA-256 (SHA-256d): **Pass 2 Message-Schedule Factorization**.

By leveraging constant-padding message words $U[8..15]$ in Pass 2 of SHA-256d ($U[8]=0x80000000$, $U[9..14]=0$, $U[15]=0x00000100$), Stage 61 factorizes message expansion recurrence equations for Pass 2 words $U[16..30]$, reducing Pass 2 candidate schedule expansion work from 672 operations down to **588 operations** (saving **84 gross operations per candidate nonce**).

When combined with **Stage 57 (Second-Order Chunk 2 Schedule Factorization)**, the combined engine:
- Saves **235 gross 32-bit arithmetic operations per candidate nonce** (151 ops from Pass 1 Chunk 2 + 84 ops from Pass 2).
- Reduces candidate evaluation work from 4,688 ops down to **4,453 operations per candidate**.
- Achieves a Maximum Factorized Engine CCF vs Baseline of **1.0527633×** (a **5.28% reduction in baseline operations**).
- Achieves an asymptotic scaling alpha $lpha = \mathbf{ 0.949881 } < 1.0$.
- Eliminated **7,691,250 cumulative net arithmetic operations** across scaling sweeps of 32,736 candidate nonces.
- Verified 100% exact output match against canonical oracle `sha256d_reference` (0 mismatches, FP=0, FN=0).

---

## 2. Quantitative Operation Ledger

| Batch Size $N$ | Total Nonces | Baseline Ops | Stage 57 Ops | Stage 61 Ops | Gross Ops Saved | Setup Ops | Net Ops Saved | CCF vs Baseline | CCF vs Stage 57 | Scaling $lpha$ | Exactness |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 16 | 96 | 464,112 | 449,958 | 441,894 | 22,560 | 342 | 22,218 | 1.050279x | 1.018249x | 0.952128 | `True` |
| 64 | 384 | 1,814,256 | 1,756,614 | 1,724,358 | 90,240 | 342 | 89,898 | 1.052134x | 1.018706x | 0.950449 | `True` |
| 256 | 1536 | 7,214,832 | 6,983,238 | 6,854,214 | 360,960 | 342 | 360,618 | 1.052613x | 1.018824x | 0.950017 | `True` |
| 1024 | 6144 | 28,817,136 | 27,889,734 | 27,373,638 | 1,443,840 | 342 | 1,443,498 | 1.052733x | 1.018854x | 0.949908 | `True` |
| 4096 | 24576 | 115,226,352 | 111,515,718 | 109,451,334 | 5,775,360 | 342 | 5,775,018 | 1.052763x | 1.018861x | 0.949881 | `True` |

---

## 3. Algebraic Mechanics of Pass 2 Factorization

In Pass 2, words $U[8..15]$ consist of fixed SHA-256 padding:
- $U[8] = 0x80000000$
- $U[9..14] = 0x00000000$
- $U[15] = 0x00000100$

Substituting these constant words into the Pass 2 recurrence $U[i] = \sigma_1(U[i-2]) + U[i-7] + \sigma_0(U[i-15]) + U[i-16]$ simplifies early expansion words $U[16..30]$:
- **$U[16]$**: $\sigma_0(U[1]) + U[0]$ (6 ops vs 14 ops $\implies$ 8 ops saved)
- **$U[17]$**: $	ext{SIGMA1\_100} + \sigma_0(U[2]) + U[1]$ (7 ops vs 14 ops $\implies$ 7 ops saved)
- **$U[18..21]$**: $\sigma_1(U[i-2]) + \sigma_0(U[i-15]) + U[i-16]$ (12 ops vs 14 ops $\implies$ 2 ops saved each)
- **$U[23]$**: $\sigma_1(U[21]) + U[16] + 	ext{SIGMA0\_80} + U[7]$ (8 ops vs 14 ops $\implies$ 6 ops saved)
- **$U[24]$**: $\sigma_1(U[22]) + U[17] + 0x80000000$ (7 ops vs 14 ops $\implies$ 7 ops saved)
- **$U[25..29]$**: $\sigma_1(U[i-2]) + U[i-7]$ (6 ops vs 14 ops $\implies$ 8 ops saved each)
- **$U[30]$**: $\sigma_1(U[28]) + U[23] + 	ext{SIGMA0\_100}$ (7 ops vs 14 ops $\implies$ 7 ops saved)

---

## 4. Exactness and Oracle Validation

Across all 32,736 candidate evaluations in Stage 61:
- **Reconstruction Mismatches:** 0
- **State Mismatches:** 0
- **Digest Mismatches:** 0
- **Predicate Mismatches:** 0
- **False Positives (FP):** 0
- **False Negatives (FN):** 0
- **Exactness Status:** **`True`**
