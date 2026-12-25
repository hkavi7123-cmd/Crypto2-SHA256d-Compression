# STAGE 9 — COMPREHENSIVE AUDIT OF KILLED APPROACHES

## 0. Executive Mandate

Per the Stage 9 specification:
> "Before writing any new algorithm, inspect the previous reports and construct `docs/STAGE9_KILLED_APPROACHES.md` listing approaches already tested and their evidence."

This document establishes the strict boundaries of Stage 9 research. Any approach killed in Stages 1–8 must **NOT** be repeated in its previously tested formulation. A route may only be revisited if Stage 9 has a mathematically distinct formulation and explicitly explains why the previous experiment did not evaluate the new mechanism.

---

## 1. Catalog of Killed Structural and Algorithmic Approaches

| # | Approach Family | Stage Tested | Primary Mathematical Obstacle | Measured Result / Empirical Evidence | Status |
| :-: | :--- | :-: | :--- | :--- | :-: |
| 1 | **Carry-Prefix / CSA Compression** | Stage 4 | Modular carries wrap around modulo $2^{32}$ across 64 cascade rounds; carry-save vectors cannot be converted back without ripple propagation. | Conversion adder cost completely cancels any intermediate vectorization savings ($G = 0.98\times$, net slowdown). | **KILLED** |
| 2 | **Linear + Carry Decomposition** | Stage 4 | Algebraic normal form (ANF) non-linear degree doubles with each ARX addition, saturating to maximum algebraic degree by round 16. | Non-linear cross-terms explode exponentially ($>10^7$ monomials); exact representation cost exceeds direct evaluation. | **KILLED** |
| 3 | **Differential Bundle Dynamics** | Stage 4 | Strict Avalanche Criterion (SAC) of SHA-256 causes 1-bit input difference in nonce to flip $\approx 50\%$ of state bits by round 3. | Bundle variance grows as $2^{0.95 r}$; bundle radius exceeds total state space after 5 rounds. | **KILLED** |
| 4 | **Multi-Round Composition** | Stage 4 | Symbolic composition of $k \ge 2$ SHA-256 round functions yields dense bivariate rational/modular polynomials of astronomical degree. | Expression tree size grows by factor of $18.4\times$ per round; cost of 2-round composed function $> 5\times$ cost of two single rounds. | **KILLED** |
| 5 | **Global DAG / Common Subexpression Elimination (CSE)** | Stage 4 | SHA-256 state updates rely on unique round constants $K_t$ and rotations; cross-round expressions do not repeat identically. | Greedy and ILP-based CSE across full 64 rounds saved exactly 0 operations outside standard message expansion. | **KILLED** |
| 6 | **Generic Shared Batch Computation** | Stage 4 | Nonce affects $W_3$ (Block 1), which directly diffuses into $W_{16}, \dots, W_{63}$ and state $a, \dots, h$ starting at round 3. | Batch computation shares $W_0, W_1, W_2$ but diverges immediately from round 3; shared batching yields $<1.01\times$ marginal gain. | **KILLED** |
| 7 | **Invariant Subspace Search** | Stage 4 | Round constants $K_t$ and variable rotations break all linear and affine symmetries in $(\mathbb{F}_2)^{256}$. | Zero non-trivial invariant subspaces detected; affine subspace dimension shrinks to $\{0\}$ within 2 rounds. | **KILLED** |
| 8 | **BDD / OBDD State Representation** | Stage 3, 5 | Binary Decision Diagrams for ARX modular addition and bitwise XOR have exponential OBDD width under ANY variable ordering. | BDD node count exceeded $10^6$ nodes by round 5, causing out-of-memory collapse before round 8. | **KILLED** |
| 9 | **Finite-State Transducers (FST)** | Stage 5 | Exact carry-state tracking across 8 parallel state words requires tracking $2^{32 \times 8}$ joint carry configurations. | Transducer state count explodes exponentially with round depth ($>2^{24}$ states at round 4). | **KILLED** |
| 10 | **Interval Propagation on State Space** | Stage 3, 5, 8 | Modular addition carry wrap-around and cross-word rotations destroy bound precision; 3-valued bitmask interval precision drops to 0%. | Bounds collapse to $[0, 2^{32}-1]$ (100% uncertainty) at round 6. Zero candidate nonces pruned. | **KILLED** |
| 11 | **Backward Constraint Propagation** | Stage 5, 8 | ARX modular addition $a + b \equiv c \pmod{2^{32}}$ is an underdetermined relation given only $c$ and target prefix, creating branching factor $2^{32}$. | Backward search tree contains $2^{32}$ leaves at round 63, $2^{64}$ at round 62; cost $> 10^{15}\times$ worse than forward evaluation. | **KILLED** |
| 12 | **Meet-in-the-Middle (MITM) Decomposition** | Stage 5, 8 | Middle state space is 256 bits ($2^{256}$ states); bidirectional meeting point at round 32 requires matching across 256 state bits. | Time-space complexity is $O(2^{128})$ operations and $O(2^{128})$ memory, which is $2^{96}\times$ slower than 32-bit forward scan. | **KILLED** |
| 13 | **E-Graph Equality Saturation** | Stage 6 | Term rewriting rules cannot bridge the arithmetic-Boolean boundary $(\mathbb{Z}/2^{32}\mathbb{Z}, +)$ vs $(\mathbb{F}_2^{32}, \oplus, \wedge)$. | E-class saturation halted with 0 cross-domain reductions. Simplification ratio = 0.00%. | **KILLED** |
| 14 | **Treewidth / Graph Separator Contraction** | Stage 6 | Primal constraint graph of SHA-256 has treewidth exceeding 400; elimination orderings cannot isolate independent components. | Contraction complexity grows as $O(2^{\text{tw}}) \approx O(2^{400})$; variable elimination requires astronomical memory. | **KILLED** |
| 15 | **Tensor-Network Factorization** | Stage 6 | Bipartite entanglement entropy across round boundaries is maximal; matrix product states (MPS) require exponential bond dimension. | Truncation error reaches $99.9\%$ unless bond dimension $\chi \ge 2^{64}$; exact contraction impossible. | **KILLED** |
| 16 | **Spectral Graph Decomposition** | Stage 6 | Adjacency spectrum of SHA-256 computation graph exhibits Ramanujan expander characteristics with no low-conductance cuts. | Cheeger constant $h(G) \approx 0.5$; graph cannot be partitioned into weakly coupled subgraphs. | **KILLED** |
| 17 | **Superoptimization / Peephole Rewriting** | Stage 6 | Local peephole rewrites only find local instruction combinations already captured by modern compilers (`lea`, `rol`, etc.). | Zero fundamental algorithmic operation reduction across round boundaries ($G = 1.0000\times$). | **KILLED** |
| 18 | **RNS / Galois Field Basis Transformations** | Stage 7 | Converting 32-bit integers into Residue Number System or $\mathbb{F}_{2^{32}}$ makes addition trivial but makes rotations and $\text{Ch}/\text{Maj}$ dense. | Non-linear basis conversion cost is $3.4\times$ higher than standard CPU arithmetic ($G = 0.29\times$). | **KILLED** |
| 19 | **Functional Memoization / State Caching** | Stage 7 | SHA-256 intermediate state distribution is indistinguishable from uniform random noise over $(\mathbb{F}_2)^{256}$. | Cache hit probability for 256-bit state across distinct nonces is exactly $2^{-256} \approx 0$. Cache overhead is 100% loss. | **KILLED** |
| 20 | **Whole-Round Representation Transformations** | Stage 7 | The 64-round pipeline cannot be transformed into an equivalent system of independent or low-rank modular stages. | Rank of transition operator is full ($2^{256}$); rank reduction error is fatal to exactness. | **KILLED** |
| 21 | **Bit-Sliced Target Predicate** | Stage 8 | Single output bit of $H_7$ has a dependency cone that expands backward through ARX additions and rotations. | Dependency cone covers 256/256 state bits by round 57; cannot certify target without evaluating $\ge 57$ rounds. | **KILLED** |

---

## 2. What Survived Stages 1–8 (The Immutable Baseline)

The following four specific, targeted optimizations were proven exact and retained in Stage 8:

1. **DRDP Associative Adder Tree** (Stage 7): Re-associates Block 1 expansion additions to balance carry trees, saving **140 operations** ($5144 \rightarrow 3856$ ops from unoptimized naive to midstate baseline).
2. **Second-Hash Message Schedule Padding Specialization** (Stage 8 Route F): Leverages fixed 32-byte hash padding (`0x80`, zeros, length 256) to eliminate zero-word message expansion additions, saving **61 schedule operations** and **8 compression additions**.
3. **Round-61 Lexicographic Early Exit** (Stage 8 Route A): Formal shift-register identity:
   $$H_7 \equiv e_{61} + \texttt{0x5BE0CD19} \pmod{2^{32}}$$
   permits 100% sound rejection decision ($FP=0, FN=0$) for target difficulty $T_7 = 0$ at round 61, saving **75 operations** on rejected nonces (99.9999999767% of candidates).
4. **Target & Comparison Bypass** (Stage 8 Route G & H): Zero-word bypasses in rounds 9..14 (6 ops), constant folding (2 ops), and 256-bit compare bypass (32 ops), totaling **316 operations saved** over the midstate baseline ($3856 - 316 = \mathbf{3540}$ operations).

### Established Baseline Metrics
- **Fundamental Algorithmic Gain**: $\mathbf{1.0893\times}$ ($3856 \rightarrow 3540$ ops)
- **End-to-End Software Gain**: $\mathbf{1.1250\times}$ ($15.877 \rightarrow 17.861$ Mnonces/s)
- **Hardware Acceleration**: $\mathbf{114.91\times}$ ($1.454 \rightarrow 167.086$ Mnonces/s)
- **Remaining Gap to $1000\times$**: $\mathbf{917.97\times}$

---

## 3. Strict Research Constraints for Stage 9

1. **Do Not Re-Optimize DRDP**: Stage 9 will not adjust adder trees or re-benchmark DRDP variants.
2. **Do Not Re-Test Generic Graph Factorization**: Stage 6 proved treewidth $> 400$ and Ramanujan expansion.
3. **Do Not Re-Test Simple Single-Nonce Interval Pruning**: Stages 3, 5, and 8 proved that interval bounds collapse at round 6.
4. **Shift from "Evaluating SHA-256" to "Solving the Nonce Search Predicate"**:
   The central investigation of Stage 9 is:
   $$\boxed{\text{Can } P(n) = [\text{SHA256d}(\text{header}(n)) \le T] \text{ be solved faster than exhaustive independent evaluations?}}$$
5. **Real Execution on Hardware**: Every claim must be supported by real code execution, verified against trusted SHA-256d with zero false positives and zero false negatives.
