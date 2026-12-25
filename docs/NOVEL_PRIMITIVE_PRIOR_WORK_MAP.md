# NOVEL COMPUTATIONAL PRIMITIVE DISCOVERY — PRIOR WORK & NOVELTY AUDIT MAP

**Document:** Comprehensive Prior-Work Audit & Novelty Identification Map  
**Project:** QUANTUM-WORK / Computational Compression  
**Objective:** Map all previously tested computational mechanisms, mathematical objects, and failure modes across all historical stages, and establish strict novelty criteria for candidate computational primitives.

---

## 1. Authoritative Classical Baseline & Integrity Constraint

The full classical SHA-256d baseline for this research project is strictly:
$$\boxed{C_{\text{baseline}} = 3,346\text{ canonical operations / candidate}}$$

All historical optimizations (Stages 10, 13, 14) are already embedded in this baseline:
- Pre-Stage 10 Baseline: 3,856 operations (midstate + DRDP adder tree)
- Stage 10: $-384\text{ ops}$ (message schedule prefix $W_0 \dots W_2$) $\to 3,472\text{ ops}$
- Stage 13: $-105\text{ ops}$ (cross-nonce schedule vectorization) $\to 3,367\text{ ops}$
- Stage 14: $-21\text{ ops}$ (state transition early-exit) $\to 3,346\text{ ops}$
- Total Historical Credit: 510 operations.
- All subsequent stages (Track B, Track CD, Phase I/II, Stages 1–4, QHFT, Next Stage): $\Delta C = 0$ new operations.
- Authoritative Verified Workload: $\mathbf{3,346\text{ operations/candidate}}$.

---

## 2. Comprehensive Classification of Previously Tested Mechanisms

| Category | Mathematical Object | Computational Mechanism | Historical Stages | Measured Result | Exactness | Primary Obstacle / Reason for Rejection | Integrated in Baseline? | Novel Primitive Re-Evaluation? |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- | :---: | :---: |
| **Algebraic Rewriting** | Associative adder re-grouping | Balancing carry-save trees in message schedule | Stage 7, 10 | 140 ops saved (early midstate) | Exact | Local instruction scheduling exhausted | YES | REJECT (Exhausted) |
| **Common Subexpression (CSE)** | Work-DAG semantic equivalence | Node unification across round computations | Phase I, Stage 4 | 247 shared nodes; 208 in baseline | Exact | Round constants $K_t$ & rotations break cross-round identity | YES | REJECT (Exhausted) |
| **Static Prefix Hoisting** | Invariant sub-DAG caching | Precomputing rounds 0–2 of Block 2 | Stage 10 | 384 ops saved | Exact | Nonce enters at $W_3$, halting prefix invariance at round 3 | YES | REJECT (Exhausted) |
| **Bitslicing & Vectorization** | Bit-plane boolean evaluation | 64-way SIMD parallel register execution | Track B, Stage 13 | 105 ops saved (schedule); $17.8\times$ wall clock | Exact | Throughput improvement only; identical logical ops executed | YES | REJECT (Execution speedup only) |
| **Differential Transitions** | Nonce delta map $S(n+d) = U_d(S(n))$ | Differential state update across candidate nonces | Track C+D, Stage 4 | Cost: 3,350 ops (> 3,346 baseline) | Exact | Nonlinear carry propagation forces full round recomputation | NO | REJECT (Overhead dominated) |
| **Boolean Circuit Synthesis** | Algebraic Normal Form (ANF) over $\mathbb{F}_2$ | Polynomial degree reduction | Stage 12 | Monomial count $>10^7$ at round 5 | Exact | Algebraic degree doubles each ARX addition ($2^t$), saturating 32 | NO | REJECT (Exponential degree explosion) |
| **Decision Diagrams** | BDD / OBDD & Transducers | Compact state space decision trees | Stage 5 | BDD node width $>10^6$ at round 5 | Exact | Carry bits create maximum graph entanglement across word widths | NO | REJECT (State space explosion) |
| **Graph Factorization** | Treewidth & Tensor Networks | Graph contraction & tensor train factorization | Stage 6 | Treewidth $>400$, Ramanujan expander graph | Exact | Primal constraint graph has no low-conductance separators | NO | REJECT (Maximal entanglement) |
| **Field Representations** | Galois Field $\mathbb{F}_{2^{32}}$ & RNS | Sub-field isomorphism | Stage 7 | Non-linear conversion penalty $3.4\times$ | Exact | Bitwise rotations ($\text{ROTR}$) become dense matrix operations in $\mathbb{F}_{2^{32}}$ | NO | REJECT (Conversion penalty) |
| **Spectral / Koopman** | Walsh-Hadamard & Dynamic Mode Decomp | Linear operator lifting $S_{t+1} = \mathcal{K} S_t$ | Stage 4 QHFT | Out-of-sample BER = 49.98% | Inexact | State trajectory is pseudorandom; rank is full ($2^{256}$) | NO | REJECT (Linearization fails) |
| **Quantum Walks** | Discrete-time classical walk simulation | Unitary interference field on search space | Stage 4 QHFT | Spearman correlation $\rho = +0.0441$ ($p=0.62$) | Inexact | Classical simulation costs $+30\text{k}$ ops; zero candidates eliminated | NO | REJECT (Zero correlation) |
| **Early Exit Certificates** | Necessary conditions on intermediate state | Aborting nonces failing target constraints | Stage 8, 14, Stage 4 QHFT | Round 62 cert saves 36 ops, costs 38 ops | Exact ($FN=0$) | Evaluating intermediate constraints exceeds bypassed tail rounds | PARTIAL | REJECT (Overhead dominated) |
| **Quotient Homomorphisms** | Projection $\psi_k : \mathbb{Z}/2^{32}\mathbb{Z} \to \mathbb{Z}/2^k\mathbb{Z}$ | Low-order carry-isolated ring filtering | Next Stage | Rotational error $>93\%$; $FN > 0$ for $k<32$ | Inexact | Theorem 1: $\text{ROTR}^r$ mixes MSBs into LSBs, breaking homomorphism | NO | REJECT (Proven mathematically impossible) |
| **Collective Interval Bounding**| Multi-nonce interval hulls $[\underline{W}, \overline{W}]$ | Range certification over nonce intervals $[n, n+K]$ | Next Stage | Convex hull expands to $[0, 2^{32}-1]$ at round 4 | Exact ($FN=0$) | Theorem 2 & 3: Rotations and modular wrap collapse precision to 0% | NO | REJECT (Proven mathematically impossible) |
| **Many-Input DAG Hoisting** | Multi-input Work Quantum $WQ_N$ | Batch sharing of all invariant Work-DAG nodes | Next Stage | 146 shared ops identified | Exact | All 146 ops already credited in Stage 10/13 historical deductions | YES | REJECT (Duplicate credit) |
| **Hardware Cache Pipelining** | Instruction prefetching & register reuse | Grouped batch memory scheduling | Next Stage | $1.50\times$ wall clock speedup; 0 ops eliminated | Exact | Hardware-only throughput; identical canonical logical work | NO | REJECT (Execution speedup only) |

---

## 3. Strict Novelty Criteria for Candidate Computational Primitives

Per Section 5 of the research mandate, a candidate qualifies as a **Novel Computational Primitive** ONLY if it satisfies all of the following non-negotiable criteria:

1. **Model Transformation:** Changes the computational representation or execution model itself.
2. **True Amortization:** One computational transformation replaces multiple logical operations across candidates.
3. **Irreducible to Known Classes:** Cannot be reduced to CSE, memoization, lookup tables, loop-invariant code motion, SIMD, multithreading, caching, heuristic prediction, or local algebraic rewrites.
4. **Sublinear Physical Cost:** Total physical work $C(N)$ can potentially grow sublinearly ($\alpha < 1.0000$) with the number of evaluated candidates.
5. **Exact Preservation:** Guarantees zero false positives ($\text{FP}=0$), zero false negatives ($\text{FN}=0$), and bitwise exactness for the useful proof-of-work decision predicate $P(n) = \mathbb{I}[F(n) \le T]$.

---

## 4. Identification of Candidate Novel Primitives

Following the audit of all 20 historical categories, the vast majority of traditional algorithmic paths (local algebraic rewriting, CSE, bitslicing, linear operators, BDDs, interval bounding, quotient rings) have been conclusively refuted.

To find genuinely new mathematical territory, we investigate three candidates from the unexplored tracks in Sections 6–15:

### Candidate 1: Trajectory Monoid Action & Semigroup Homomorphism (Track A & Track B)
- **Concept:** View the 64 round transitions of SHA-256 not as a sequence of discrete arithmetic instructions, but as elements of a transformation monoid $\mathcal{M}$ acting on the 256-bit state space $\mathcal{S} = (\mathbb{Z}/2^{32}\mathbb{Z})^8$.
- **Hypothesis:** Does there exist a compact generator decomposition of the composed round transformation $\mathcal{T} = \mathcal{R}_{63} \circ \dots \circ \mathcal{R}_0$ that acts collectively on a parameterized trajectory family $\{S(n)\}_{n \in R}$ with sublinear cost?

### Candidate 2: Polynomial Evaluation via Multipoint Fast Chinese Remaindering (Track G & Track I)
- **Concept:** Formulate the mining predicate over an ensemble of $N$ nonces as evaluating an exact polynomial or rational function $P(x)$ across $N$ evaluation points $\{n_1, \dots, n_N\}$ using Moenck-Borodin subproduct trees / Fast Multipoint Evaluation over a suitable finite field or ring.
- **Hypothesis:** In algebraic computation, evaluating a degree-$D$ polynomial at $N$ points can be performed in $O(M(D) \log N)$ operations rather than $O(N \cdot D)$. Does SHA-256d admit an exact algebraic embedding where fast multipoint evaluation reduces the physical work per point below 3,346 operations?

### Candidate 3: Residue Intersect Duality & Congruence Sieve (Track F & Track G)
- **Concept:** Reformulate the target threshold inequality $F(n) \le T$ not as evaluating the forward hash, but as a dual system of simultaneous modular congruence constraints across prime moduli $p_1, p_2, \dots, p_m$ where carries are eliminated and addition is exact.
- **Hypothesis:** Can candidates that violate target constraints be filtered via a residue sieve without computing forward ARX carry propagation?
