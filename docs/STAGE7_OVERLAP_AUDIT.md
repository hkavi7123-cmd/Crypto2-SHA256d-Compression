# Stage 7 Overlap Audit & Research Distinction

## 1. Compliance with Non-Duplication Mandate

Stage 7 attacks the **exact representation transformation** of the global 64-round function $F_{64}: X \to Y$.
It strictly avoids repeating the killed approaches of Stages 1–6 (PCA, Koopman, BDDs, DAG/CSE, treewidth elimination, carry-prefix circuits, local Ch/Maj rewriting, etc.).

## 2. Route-by-Route Overlap Audit Matrix

| Route | Prior Overlap | New Object | Why Genuinely New | Decision |
| :--- | :--- | :--- | :--- | :---: |
| **Route A: Exact Whole-Round Function Transformation** | Stage 4 wire-shift identities (h64 = e61); Stage 6 local 1-8 round superoptimization. | Exact closed-form mathematical operator G_k: (S_t, W_t..W_{t+k}) -> S_{t+k} for k in {2,4,8,16}, eliminating intermediate state registers and fusing multi-round additions. | Operates on the round-group operator as a single algebraic mapping rather than chained round circuits. | `PROCEED` |
| **Route B: ARX Algebraic Change of Basis** | Stage 4 carry-prefix adder circuits and linear+carry decomposition. | Exact change of algebraic basis (Residue Number Systems, redundant carry-save coordinates, parity-plane decompositions) bridging F_2^32 and Z/(2^32 Z). | Attacks the representation basis of the entire mixed algebraic state rather than circuit adder implementations. | `PROCEED` |
| **Route C: Functional Decomposition (Horizontal & Vertical)** | Stage 5 BDD nonce-space interval partitioning. | Exact functional decomposition F(x) = Q(P_1(x), ..., P_m(x)) into lower-dimensional coordinate functions across bit planes and state slices. | Decomposes the mathematical function F itself rather than the input domain of nonces. | `PROCEED` |
| **Route D: Exact Functional Memoization Beyond Stage 5** | Stage 5 syntactic node memoization and shared schedule caching. | Semantic memoization modulo group transformations (rotation conjugacy, XOR translation, complement symmetry). | Identifies canonical equivalence classes under group actions even when concrete inputs differ syntactically. | `PROCEED` |
| **Route E: Exact Algebraic Factorization Across Rounds** | Stage 6 intra-round e-graph equality saturation. | Cross-round nonlinear term factorization: identifying invariant nonlinear kernels shared between round t and round t+k. | Examines algebraic factorability across multi-round temporal dependencies. | `PROCEED` |
| **Route F: Semantic Circuit Refactoring** | Stage 6 bounded 3-input gate superoptimization. | Macro-pattern refactoring: recognizing composite ARX butterflies, nested modular chains, and rotation-XOR cancellation trees. | Targets macro-level cryptographic motifs rather than isolated gate triples. | `PROCEED` |
| **Route G: Round-Transition Operator Analysis** | Stage 6 empirical metric sweep across rounds (treewidth, ANF degree). | Exact operator decomposition F_r = P_r o L_r (affine/nonlinear split) to determine the exact algebraic nature of the Round-4 transition. | Directly analyzes the mathematical operator representation of F_r rather than statistical graph metrics. | `PROCEED` |
| **Route H: Exact Low-Rank / Separable Function Decomposition** | Stage 6 tensor-network DAG contraction. | Exact functional separation rank r_exact = min { r : F(x, y) = sum_{i=1}^r A_i(x) B_i(y) } over reduced-width instances. | Measures intrinsic functional rank of the mapping itself, independent of graph triangulation heuristics. | `PROCEED` |
| **Route I: Exact Multi-Input Functional Transformation** | Stage 4 & 5 batch evaluation of adjacent nonces. | Higher-order multi-point operator F_N(X_1..X_N) investigating whether N evaluations can scale sublinearly in fundamental work. | Applies algebraic multi-point evaluation theory to test asymptotic scaling with N. | `PROCEED` |
| **Route J: Search for a New Evaluation Algorithm** | Stage 5 backward AST preimage expansion and hybrid switching. | Novel evaluation algorithms: bidirectional meet-in-the-middle evaluation, residue system evaluation, and recursive divide-and-conquer evaluation. | Synthesizes an entirely different algorithmic evaluation procedure for the 64-round transformation. | `PROCEED` |

## 3. Audit Conclusion

All 10 proposed routes have been confirmed as distinct mathematical and computational formulations. All 10 routes are authorized to proceed.
