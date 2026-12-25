# LITERATURE REVIEW AND PRIOR WORK AUDIT: EXACT PoW SEARCH COMPRESSION VIA CRYPTANALYTIC STRUCTURE

**Project:** QUANTUM-WORK / Computational Compression  
**Stage:** Exact PoW Search Compression via Cryptanalytic Structure  
**Date:** September 2026  
**Document:** `docs/NEXT_STAGE_LITERATURE_AND_PRIOR_WORK.md`  

---

## 1. Executive Mandate & Purpose

Per Section 19 of the Research Specification:
> "Before implementing anything, inspect the existing repository reports and create:
> `docs/NEXT_STAGE_LITERATURE_AND_PRIOR_WORK.md`
> List which prior approaches are already exhausted.
> If a proposed experiment duplicates an earlier experiment, STOP and explain why it is genuinely different before implementing it."

This document inventories the prior completed research stages, specifies the verified baseline, details the exhausted approaches that must not be blindly re-run, and formalizes how each of the 10 experiments in this stage (Experiments A–J) investigates a mathematically distinct cryptanalytic search hypothesis.

---

## 2. Established Authoritative Baseline

* **Canonical SHA-256d Logical Baseline:** **3,346 logical operations / candidate** (established at Round 61 early rejection boundary).
* **Previous Verified Architecture:** **$\approx 68\times$ execution / throughput improvement** (64-way bitsliced AVX2 execution; strictly hardware/energy/throughput optimization, not algorithmic compression).
* **Algorithmic State Compression Factor ($\text{SCF}_{\text{logical}}$):** **$1.0000\times$**.
* **Consensus Exactness:** $\text{FP}=0, \text{FN}=0$, 0 bitwise mismatches against canonical SHA-256d on all validated headers.
* **Target Milestone:** $\text{SCF} \ge 10^9$ (with intermediate milestones $10^3\times, 10^6\times$).

---

## 3. Catalog of Exhausted Approaches Across Prior Stages

| Prior Stage | Investigated Hypothesis | Primary Mathematical Obstacle Identified | Measured Verdict | Status |
|---|---|---|---|---|
| **Stage 3–5: State-Space & Algebraic Forms** | BDD/ROBDD, ANF, and affine decomposition of SHA-256 rounds | Non-linear degree of ARX addition doubles each round, saturating to degree 32 by round 16; BDD width explodes exponentially ($>10^6$ nodes by round 5). | $\text{SCF} = 1.0000\times$; representation cost exceeds $10^7$ ops. | **EXHAUSTED** |
| **Stage 6: Computational Graph Factorization** | Treewidth contraction, Ramanujan expander cuts, tensor networks | Treewidth of SHA-256 constraint graph $> 400$; bipartite entanglement entropy is maximal; MPS bond dimension requires $\chi \ge 2^{64}$. | Simplification ratio 0.00%; tensor truncation loses exactness. | **EXHAUSTED** |
| **Stage 7: Basis Transformations & Round Folding** | Residue Number Systems (RNS), Galois field bases $\mathbb{F}_{2^{32}}$, whole-round memoization | Transition operator has full rank $2^{256}$; cache hit rate $2^{-256} \approx 0$; basis conversion between $+$ and $\oplus$ costs $3.4\times$ more than native CPU. | Net slowdown ($0.29\times$). | **EXHAUSTED** |
| **Stage 8: Single-Candidate Interval Pruning** | 3-valued bitmask interval propagation across single nonces | Carry-wrap modulo $2^{32}$ and bitwise rotations destroy interval bounds; uncertainty reaches 100% by round 6. | Zero candidates pruned before round 61. Baseline set at 3,346 ops. | **EXHAUSTED** |
| **Stage 11–12: Target Predicate Compression** | Reduced Ordered BDDs, Decision Trees, SMT/SAT solving of $P(x) \le T$ | Direct CNF representation requires $>3.7\times 10^6$ ops; SAT solver CDCL branching exceeds forward hash cost. | $\text{SCF} = 1.0000\times$. | **EXHAUSTED** |
| **Stage 13: Message Schedule Compression** | Nonce-dependent schedule $W_{16} \dots W_{63}$ folding and linear relations | Nonce in $W_3$ injects into $W_{16}, W_{17}$ with non-linear $\sigma_0, \sigma_1$; message schedule forms full-rank diffusion cone. | $\text{SCF} = 1.0000\times$. | **EXHAUSTED** |
| **Stage 14: Extranonce / Merkle-Root Folding** | Inter-block Merkle stream sharing across $(E, N)$ manifold | Merkle root straddles Block 0 bytes 36..63 ($W_9 \dots W_{15}$) and Block 1 bytes 64..67 ($W_0$); modifying $E$ invalidates Block 0 midstate, adding 97,280 ops. | $\text{SCF}_{\text{non-amortized}} = 0.0332\times$ ($30\times$ penalty); $\text{SCF}_{\text{amortized}} = 1.0000\times$. | **EXHAUSTED** |

---

## 4. Distinct Cryptanalytic Search Framing for the Current Stage

The current stage does **NOT** attempt to evaluate single-candidate SHA-256 faster. Instead, it formulates the mining problem as a **cryptanalytic search reduction problem**:
$$\text{SEARCH}(X, T) \longrightarrow \text{TRANSFORM}(X, T) \longrightarrow \text{SEARCH}(Y, T), \quad |Y| \ll |X|$$

Below is the differentiation matrix showing how Experiments A through J differ fundamentally from exhausted prior work:

| Experiment | Distinct Mathematical Formulation | How It Differs From Exhausted Approaches |
|---|---|---|
| **A. Solution-Set Geometry** | Spatial point process analysis of $S_T = \{n \in [0, 2^B-1] \mid \text{SHA256d}(H(n)) \le T\}$ across metric spaces $(\mathbb{Z}/2^B\mathbb{Z}, |\cdot|)$ and $(\mathbb{F}_2^B, d_H)$. Tests spacing, clustering, and autocorrelation. | Prior work evaluated individual hash outputs. Experiment A analyzes the multi-point spatial geometry of the preimage variety $S_T$ itself to test for non-random lattice or cluster structures. |
| **B. Prefix Conditional Search** | Conditional measure $P(\text{valid} \mid \text{prefix} = p)$ with formal exact elimination certificates. | Prior interval propagation attempted forward interval arithmetic on state words. Experiment B tests whether entire prefix subtrees $\{p \cdot 2^{32-k} + r\}$ can be rigorously proven disjoint from $S_T$ without full subtree traversal. |
| **C. Backward Target Constraints** | Constraint propagation backward from the target boundary: $\text{Target } T \implies \text{State}_{64} \implies \dots \implies \text{State}_{r} \implies W_3(N)$. | Prior backward work tested naive SAT encodings of full SHA-256d. Experiment C explicitly measures the exact preimage branching factor $\beta(r)$ step-by-step backward from the target constraint. |
| **D. Differential Search** | Search for an exact invariant $I(n) = I(n')$ over differential pairs $(n, n+2^k)$ such that $P(n) = P(n')$ is guaranteed. | Prior differential work tracked average avalanche variance. Experiment D searches for exact equivalence classes $\mathcal{C}_i$ in which valid/invalid status is invariant, allowing bulk candidate skipping. |
| **E. Multi-Nonce Symbolic Recurrence** | Recurrence relations $F(n_0 + i) = \mathcal{R}(F(n_0 + i - 1))$ with sublinear amortized step cost $O(1)$ or $O(\log N)$. | Prior batching evaluated $M$ independent instances. Experiment E tests whether the transition operator between adjacent candidate states can be contracted into a lower-complexity symbolic update. |
| **F. Carry-Pattern / Addition Structure** | Finite-state automaton (FSA) modeling of multi-operand carry propagation across adjacent nonces. | Prior carry-save adder (CSA) work tested vectorization. Experiment F tests whether carry configurations collapse into a finite-state machine with $O(1)$ or $O(\log N)$ state complexity across nonce sweeps. |
| **G. Meet-in-the-Middle (MITM) Search** | Exact split $\text{PREFIX}(N_{\text{low}}) + \text{SUFFIX}(N_{\text{high}})$ matching against internal state constraints, including Hash1 $\to$ Hash2 feed-forward. | Prior MITM work only assessed naive round-32 midpoint meeting. Experiment G evaluates whether structural decomposition can exploit the low-entropy padding in Hash2 to reduce search complexity below 3,346 ops. |
| **H. Target-Directed Inversion** | Partial backward inversion constrained strictly by the high zero bits of $T$, testing early elimination before full evaluation. | Prior work computed full 64+64 rounds. Experiment H evaluates whether matching the MSBs of Hash2 imposes enforceable algebraic constraints on Hash1 intermediate words without false negatives. |
| **I. Random-Oracle Null Model** | Mathematical control model $R(x)$ drawn from a uniform pseudorandom function family with identical domain, range, and target threshold. | **Mandatory scientific control**: Separates genuine cryptanalytic structure from statistical artifacts of small sample spaces. |
| **J. Reduced-Round Escalation** | Escalation ladder $r \in [1, 2, 4, 8, 16, 24, 32, 48, 64]$ tracking the exact round threshold where any candidate shortcut degrades or collapses. | Ensures no reduced-round artifact is falsely reported as a full SHA-256d algorithmic shortcut. |

---

## 5. Methodological Protocols

1. **Strict Accounting:** All precomputation, state tracking, table lookups, memory allocation, and proof verification costs are charged against the candidate budget.
2. **Consensus Exactness:** Zero tolerance for false positives ($\text{FP} = 0$), false negatives ($\text{FN} = 0$), or hash mismatches.
3. **Reproducibility:** Every experiment must be fully automated, testable via unit tests, and executed via a master script producing structured JSON summaries.
4. **Anti-Fabrication:** Classifications must adhere to formal evidentiary categories: `MEASURED`, `EXPERIMENTALLY SUPPORTED`, `FORMALLY DERIVED`, `FALSIFIED`, or `HYPOTHESIS`.
