# STAGE 10 — NOVELTY & PRIOR-ART AUDIT

**Auditor**: Independent Technical Audit Agent  
**Date**: September 27, 2026  
**Repository**: `D:/crypto2`  

Per Section 3 of the Stage 10 Specification:
> "Compare every Stage 10 optimization against:
> - Stage 7
> - Stage 8
> - Stage 9
> Determine whether any of the 466 saved operations were already counted previously.
> For every optimization mark:
> - NEW IN STAGE 10
> - REUSED FROM EARLIER STAGE
> - COMBINATION OF EARLIER METHODS
> - UNCLEAR"

---

## 1. Lineage of Algorithmic Reductions (Stages 7 through 10)

| Research Stage | Validated Per-Candidate Cost | Baseline Reference | Validated Gain | Core Mechanism Introduced |
| :---: | :---: | :---: | :---: | :--- |
| **Stage 7** | 3,856 ops | Naive 5,144 ops | **$1.3340\times$** | Midstate precomputation on Block 0 + DRDP balanced associative adder trees. |
| **Stage 8** | 3,540 ops | Midstate 3,856 ops | **$1.0893\times$** | Hash 2 schedule zero pruning (61 ops), compression zero bypass (8 ops), round 61 early exit (75 ops), compare bypass (32 ops). |
| **Stage 9** | 3,540 ops / 3,458 ops (batch) | Midstate 3,856 ops | **$1.0893\times$** | Proved 5 lower-bound complexity theorems; identified 82-op contiguous batch sharing in unoptimized Block 1. |
| **Stage 10 (Current)** | **3,472 ops** | Midstate 3,856 ops | **$1.1106\times$** | Block 1 schedule padding pruning (122 ops), round 3 constant folding (17 ops), round 4 mask specialization (6 ops), rounds 5..14 zero bypass (10 ops). |

---

## 2. Optimization Classification Matrix

| Optimization Component | Ops Saved | Originating Stage | Classification | Notes on Novelty |
| :--- | :---: | :---: | :---: | :--- |
| **Block 1 Schedule Padding Pruning** | **122** | Stage 10 (Route C) | $\mathbf{NEW\ IN\ STAGE\ 10}$ | First rigorous elimination of $W_{16 \dots 30}$ padding terms in Block 1 schedule; $W_{20}$ direct MSB XOR, $W_{21}$ direct $\sigma_1$, $W_{22 \dots 29}$ zero pruning. |
| **Block 1 Round 3 Constant Folding** | **17** | Stage 10 (Route F) | $\mathbf{NEW\ IN\ STAGE\ 10}$ | Precomputing $C_{\text{round3}}$ and $C_{T2}$ folds round 3 from 20 ops down to exactly 3 modular additions per candidate. |
| **Block 1 Round 4 Mask Specialization** | **6** | Stage 10 (Route F) | $\mathbf{NEW\ IN\ STAGE\ 10}$ | Precomputes $M_1, M_0, Ch_1, Ch_0, C_{\text{round4}}$ using invariant state registers $a_3 \dots h_3$, reducing round 4 from 20 ops to 14 ops. |
| **Block 1 Rounds 5..14 Zero Bypass** | **10** | Stage 10 (Route F) | $\mathbf{NEW\ IN\ STAGE\ 10}$ | Skips $T_1 + W_t$ addition across rounds 5..14 in Block 1 where $W_t == 0$. |
| **Block 1 Rounds 0..2 Precomputation** | **60** | Stage 9 (Route E) | $\mathbf{REUSED\ FROM\ EARLIER\ STAGE}$ | First analyzed in Stage 9 multi-nonce batching; integrated into single-candidate header evaluation in Stage 10. |
| **Hash 2 Schedule Zero Pruning** | **61** | Stage 8 (Route F) | $\mathbf{REUSED\ FROM\ EARLIER\ STAGE}$ | Padding zero pruning on Hash 2 schedule ($W_{16 \dots 31}$) established in Stage 8. |
| **Hash 2 Compression Zero Bypass** | **6** | Stage 8 (Route F) | $\mathbf{REUSED\ FROM\ EARLIER\ STAGE}$ | Zero-word bypass in rounds 9..14 of Hash 2 established in Stage 8. |
| **Hash 2 Constant Folding** | **2** | Stage 8 (Route F) | $\mathbf{REUSED\ FROM\ EARLIER\ STAGE}$ | Folding $K_8+W_8$ and $K_{15}+W_{15}$ established in Stage 8. |
| **Round 61 Lexicographic Early Exit** | **68** | Stage 8 (Route A) | $\mathbf{REUSED\ FROM\ EARLIER\ STAGE}$ | Shift-register early exit at round 61 ($e_{61} \ne \texttt{0xA41F32E7}$) established in Stage 8. |
| **256-bit Compare & Unpack Bypass** | **32** | Stage 8 (Route G) | $\mathbf{REUSED\ FROM\ EARLIER\ STAGE}$ | Skipping 256-bit integer formatting on early rejection established in Stage 8. |
| **Multi-Nonce Batch Deduction (-82 ops)** | **(-82)** | Stage 9 (Route E) | $\mathbf{COMBINATION\ ERROR\ (DOUBLE\ COUNTED)}$ | Deducted 82 ops in Route H that were already factored out in Route F. Disallowed by audit. |

---

## 3. Net Genuinely New Contributions in Stage 10

- **New Operations Saved in Stage 10**:
  $$\text{Block 1 Schedule Pruning (122)} + \text{Round 3 Folding (17)} + \text{Round 4 Masks (6)} + \text{Rounds 5..14 Zero Bypass (10)} = \mathbf{155\text{ ops in Block 1}}$$
  Replacing the Stage 8 Block 1 DRDP tree reduction (which saved 140 ops), Stage 10's deep partial evaluation and schedule pruning achieve **215 total operations saved in Block 1** ($1912 \rightarrow 1697$ ops).
- **Net Incremental Savings Over Stage 8**:
  $$\Delta = 3540 \text{ (Stage 8 Best)} - 3472 \text{ (Stage 10 Validated)} = \mathbf{68\text{ operations removed per candidate}}$$
- **Incremental Fundamental Gain**:
  $$G_{\text{incremental}} = \frac{3,540}{3,472} = \mathbf{1.0196\times} \quad (+1.96\% \text{ beyond Stage 8})$$

---

## 4. Audit Verdict on Novelty

$$\boxed{\mathbf{STAGE\ 10\ NOVELTY:\ PARTIALLY\ NEW}}$$
- The Stage 10 pipeline is a synthesis of verified optimizations from Stage 8 (Hash 2 specialization, early exit, compare bypass) and **genuinely new discoveries in Stage 10** (Block 1 schedule padding pruning, round 3 constant folding, round 4 mask specialization, MSB addition-XOR identity).
- The pipeline represents an authentic, functioning reduction from **3,540 ops to 3,472 ops** ($+1.96\%$ over Stage 8; $+11.06\%$ over midstate baseline).
- The claimed jump from 3,540 ops to 3,390 ops was invalid due to double-counting the Block 1 setup.
