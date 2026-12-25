# STRICT BITCOIN MINING WORK COMPRESSION — PRIOR WORK & LAYER AUDIT MAP

**Document:** Mining-Work Layer Prior Work Audit and Novelty Map  
**Project:** QUANTUM-WORK / Strict Bitcoin Mining Work Compression  
**Objective:** Map all historical investigations, differentiate the single-hash layer from the mining-work layer, audit all previous optimization categories, and define non-overlapping candidate models at the mining-work level.

---

## 1. Authoritative Classical Baseline & Invariance Rule

The canonical computational baseline for our research accounting remains strictly:
$$\boxed{C_{\text{baseline}} = 3,346\text{ canonical operations / candidate}}$$

### Historical Deductions Already Audited and Integrated:
- **Pre-Stage 10 Midstate Baseline:** $3,856\text{ operations/candidate}$
- **Stage 10 (Message Schedule Prefix Sharing):** $-384\text{ operations}$
- **Stage 13 (Cross-Nonce Schedule Vectorization):** $-105\text{ operations}$
- **Stage 14 (State Transition Early Exit):** $-21\text{ operations}$
- **Total Historical Reductions:** $384 + 105 + 21 = 510\text{ operations}$
- **Authoritative Baseline:** $3,856 - 510 = \mathbf{3,346\text{ operations/candidate}}$
- **All Later Stages (Track B, Track CD, Phase I/II, Stages 1–4, QHFT, Next Stage, Novel Primitive):** $\Delta C = 0$ new operations.

---

## 2. Shift in Research Layer: Single-Hash vs. Mining-Work Layer

| Research Dimension | Single-Hash Layer (Historical Stages) | Mining-Work Layer (This Stage) |
| :--- | :--- | :--- |
| **Central Question** | "Can SHA-256d itself be evaluated in fewer operations for a single input?" | "Can the total computational work of the Bitcoin mining search be reduced or certified collectively?" |
| **Input Domain** | Fixed 80-byte header block with single nonce $n$ | Search space $\mathcal{X} = \{nNonce, nTime, \text{extraNonce}, \text{version}\}$ |
| **Output Goal** | Full 256-bit digest $\text{SHA256d}(H \parallel n)$ | Exact consensus decision predicate: $\mathbb{I}[\text{SHA256d}(H(x)) \le T] = 1$ |
| **Evaluated Primitives** | Instruction scheduling, ANF, BDD, Walsh, Koopman, RNS | Candidate-space factorization, inverse search, collective target bounding |
| **Primary Limitation** | 64 cascade ARX rounds prevent linear shortcuts | Bitcoin PoW requires producing an exact valid header meeting network target $T$ |

---

## 3. Exhaustive Classification of Historical Methods vs. Mining Layer

| Category | Previously Tested Mechanism | Single-Hash Outcome | Mining-Work Layer Relevance | Status for This Stage |
| :--- | :--- | :--- | :--- | :---: |
| **Midstate Hoisting** | Precompute Block 1 of Hash 1 | 384 ops saved | Already assumes Merkle root is fixed; rolling extraNonce breaks midstate | `BASELINE_INTEGRATED` |
| **SIMD Bitslicing** | 64-way parallel bit-plane execution | $17.8\times$ wall clock; 0 work reduction | Evaluates identical logical work; throughput only | `EXECUTION_SPEEDUP_ONLY` |
| **Early Exit (Round 61/62)** | Abort nonces failing $H_{64} \le T$ at round 61 | 21 ops saved in Stage 14; 36 saved / 38 cost in QHFT | Evaluated on single nonces; already integrated into 3346 baseline | `BASELINE_INTEGRATED` |
| **Differential Transitions** | Delta state operator $S(n+d) = U_d(S(n))$ | Cost 3,350 ops (> 3,346 baseline) | Carry diffusion across nonces prevents cheap delta transitions | `OVERHEAD_DOMINATED` |
| **Backward Inversion (MITM)** | Meeting forward/backward at round 32 | Boundary space $2^{128}$ intractable | Middle state space $2^{256}$ prevents meeting-in-the-middle | `INTRACTABLE` |
| **Subproduct Polynomials** | Fast Multipoint Evaluation over subproduct trees | Degree $>2^{32}$; cost $>626\times$ baseline | Astronomical polynomial degree cannot be divided efficiently | `ASTRONOMICAL_OVERHEAD` |
| **Residue Number Systems** | RNS representation over prime moduli | CRT reconstruction cost $>69\times$ baseline | Rotations are non-arithmetic modulo $p_i$, requiring CRT | `CRT_PENALTY` |
| **Quotient Homomorphisms** | Projection $\psi_k(x) = x \bmod 2^k$ | Rotations break commutativity; $FN > 0$ | Low-order carry isolation destroyed by bit rotations $\text{ROTR}$ | `EXACTNESS_VIOLATION` |
| **Collective Interval Hulls** | Interval bounds $[\underline{W}, \overline{W}]$ over nonce ranges | Convex hull spans $[0, 2^{32}-1]$ at round 4 | Rotations collapse interval precision to 0% pruning power | `ZERO_PRUNING_POWER` |

---

## 4. Selection of Three Candidate Mining-Work Models

To explore the **Mining-Work Layer** without repeating single-hash optimization or previous failed routes, we select three distinct candidate models for rigorous evaluation:

### Candidate Model 1: Multidimensional Header-Space Factorization (Track D & Track E)
- **Concept:** In practical Bitcoin mining, miners vary both $nNonce$ (word 3 of Block 2) and the coinbase $\text{extraNonce}$ (which modifies the Merkle root in Block 1).
- **Hypothesis:** Does there exist an optimal multi-dimensional trajectory schedule across $(nNonce, \text{extraNonce})$ where shared subgraphs across multiple Merkle roots allow amortized physical work per candidate to drop below 3,346 operations?

### Candidate Model 2: Inverse Target-Constrained Search via Backward ARX Relaxation (Track F & Track C)
- **Concept:** Rather than guessing nonces forward and verifying $\text{SHA256d}(H \parallel n) \le T$, start from the target boundary constraint at Hash 2 round 64 ($H_{64} \le T$) and propagate valid algebraic preimages backward toward Hash 1 to directly extract qualifying nonces.
- **Hypothesis:** Can backward constraint propagation identify valid nonces in fewer physical operations than forward evaluation?

### Candidate Model 3: Collective Pre-Hash Filter via Sound Necessary Conditions on Hash 1 Digest (Track B & Track G)
- **Concept:** In Bitcoin PoW, Hash 2 compresses the 32-byte output of Hash 1: $\text{Hash2} = \text{SHA256}(\text{Hash1} \parallel \text{padding})$. For the final digest to satisfy $\text{Digest} \le T$, the Hash 1 output vector must satisfy specific necessary conditions.
- **Hypothesis:** Does there exist an exact, sound necessary condition on Hash 1 ($C(\text{Hash1}) = 0 \implies \text{Hash2} > T$) that can eliminate nonces before executing Hash 2, with $\text{FP}=0$ and $\text{FN}=0$, such that the cost of evaluating $C$ is strictly less than Hash 2 execution?
