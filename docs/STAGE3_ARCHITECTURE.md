# STAGE 3 — COMPUTATIONAL COMPRESSION COMPILER: SYSTEM ARCHITECTURE

**System:** Domain-Agnostic Computational Compression Compiler  
**Stage:** Stage 3  
**Date:** 2026-09-28  
**Infrastructure Integration:** ENTROPY-IR, Multi-Resource Cost Ledger, Exactness Verification Gate  

---

## 1. Architectural Pipeline

```
                               +-------------------------------------+
                               |           Source Workload           |
                               | (Pure Functions, Loops, Ensembles)  |
                               +------------------+------------------+
                                                  |
                                                  v
                               +-------------------------------------+
                               |       Component A: Tracer           |
                               | (compiler/trace/execution_tracer.py)|
                               +------------------+------------------+
                                                  | ExecutionTrace
                                                  v
                               +-------------------------------------+
                               |       Component B: Compiler IR      |
                               |      (compiler/ir/compiler_ir.py)   |
                               +------------------+------------------+
                                                  | IRProgram / IRNode
                                                  v
                               +-------------------------------------+
                               |   Component C: Canonicalizer        |
                               | (compiler/canonical/canonicalizer.py|
                               +------------------+------------------+
                                                  | Canonical IR & Signatures
                                                  v
                               +-------------------------------------+
                               |   Component D: Factorization Engine |
                               | (compiler/factorization/factorizer.py|
                               +------------------+------------------+
                                                  | Shared & Residual DAGs
                                                  v
                               +-------------------------------------+
                               |   Component E: Transform Discovery  |
                               | (compiler/transform/discovery.py)   |
                               +------------------+------------------+
                                                  | TransformationCandidates
                                                  v
                               +-------------------------------------+
                               |     Component F: Cost Auditor       |
                               | (compiler/accounting/cost_auditor.py|
                               +------------------+------------------+
                                                  | CCR(N), mu(N), Rejection
                                                  v
                               +-------------------------------------+
                               |   Component G: Exactness Verifier   |
                               | (compiler/exactness/verifier.py)    |
                               +------------------+------------------+
                                                  | EXACT / NUMERICAL / INVALID
                                                  v
                               +-------------------------------------+
                               |   Component H: Global Ledger        |
                               | (compiler/accounting/global_ledger.py|
                               +------------------+------------------+
                                                  | Set-Union De-duplication
                                                  v
                               +-------------------------------------+
                               |   Component I: Code Generator       |
                               | (compiler/codegen/target_codegen.py)|
                               +------------------+------------------+
                                                  | Transformed Target Code (.py)
                                                  v
                               +-------------------------------------+
                               |   Independent-vs-Transformed Bench  |
                               | (experiments/stage3/stage3_bench.py)|
                               +-------------------------------------+
```

---

## 2. Mathematical Formalization & Data Models

### 2.1 Execution Tracer & IR Node Representation
An atomic trace event represents an executed operation step:
$$\tau = \langle \text{order}, \text{wq\_id}, \text{op}, \mathbf{x}_{\text{in}}, y_{\text{out}}, \mathbf{c}, \text{resource}, \text{cost}, \sigma, \mathbf{deps}, \text{instance\_id}, \text{region\_id} \rangle$$
where:
- $\text{op} \in \text{OpType}$ is the canonical atomic operation.
- $\sigma$ is the deterministic semantic signature:
  $$\sigma = \text{SHA256}(\text{op} \parallel \text{type} \parallel \text{sorted}(\mathbf{c}) \parallel \text{input\_signatures})$$
- $\text{instance\_id} \in \{0, \dots, N-1\}$ tracks the candidate index.
- $\text{region\_id} \in \{\text{"STATIC"}, \text{"LOOP"}, \text{"KERNEL"}, \text{"REDUCTION"}\}$ categorizes the execution scope.

### 2.2 Semantic Canonicalization Rules
A node $v$ is transformed into canonical normal form $v^* = \mathcal{C}(v)$ under the following deterministic equational rewrite system:
1. **Commutative Normalization:**
   For any commutative binary operator $\odot \in \{+, \times, \oplus, \land, \lor\}$:
   $$\text{val\_id}(u_1) > \text{val\_id}(u_2) \implies (u_1 \odot u_2) \to (u_2 \odot u_1)$$
2. **Constant Folding:**
   If all operands are compile-time constants $\mathbf{c} \in \mathbb{R}^k$:
   $$v \to \text{CONSTANT}(f_{\text{eval}}(\text{op}, \mathbf{c}))$$
3. **Identity & Annihilator Elimination:**
   $$x + 0 \to x, \quad x \times 1 \to x, \quad x \times 0 \to 0, \quad x \oplus 0 \to x, \quad x \land 1 \to x$$
4. **Common Subexpression Elimination (CSE):**
   If $\exists u \in \mathcal{G}$ such that $\sigma(u) = \sigma(v)$ and $\text{deps}(u) = \text{deps}(v)$:
   $$v \to u$$

### 2.3 Graph Factorization
Given an ensemble Work-DAG $\mathcal{G}_{\text{ensemble}} = \bigcup_{i=1}^N \mathcal{G}_i$:
1. **Shared Subgraph Isolation:**
   $$\mathcal{G}_{\text{shared}} = \{ v \in \mathcal{G}_{\text{ensemble}} \mid \text{instance\_count}(v) = N \lor v \in \text{InvariantRoots} \}$$
2. **Residual Subgraph Formulation:**
   For each candidate $i \in \{1, \dots, N\}$:
   $$\mathcal{G}_{\text{residual}, i} = \mathcal{G}_i \setminus \mathcal{G}_{\text{shared}}$$
3. **Boundary Cut & Interface:**
   The interface $\mathcal{I}_i$ is the set of values produced in $\mathcal{G}_{\text{shared}}$ and consumed in $\mathcal{G}_{\text{residual}, i}$:
   $$\mathcal{I}_i = \{ y(u) \mid u \in \mathcal{G}_{\text{shared}} \land \exists w \in \mathcal{G}_{\text{residual}, i} : u \to w \}$$

### 2.4 Multi-Resource Cost Auditing & Acceptance Gate
For any proposed transformation $(\mathcal{G}_{\text{shared}}, \{\mathcal{G}_{\text{residual}, i}\}_{i=1}^N)$:
$$C_{\text{independent}}(N) = N \cdot C(1)$$
$$C_{\text{transformed}}(N) = W(\mathcal{G}_{\text{shared}}) + \sum_{i=1}^N W(\mathcal{G}_{\text{residual}, i}) + W_{\text{construction}} + W_{\text{lookup}} + W_{\text{verification}} + W_{\text{transfer}}$$
The transformation is accepted if and only if **BOTH** conditions hold:
$$\text{CCR}(N) = \frac{C_{\text{independent}}(N)}{C_{\text{transformed}}(N)} > 1.0 \quad \land \quad \mu(N) = \frac{C_{\text{transformed}}(N) - C_{\text{transformed}}(N/2)}{(N/2) \cdot C(1)} < 1.0$$
If $C_{\text{transformed}}(N) \ge C_{\text{independent}}(N)$, it is classified as `OVERHEAD_DOMINATED` (if residual alone is smaller) or `NO_COMPUTATIONAL_REDUCTION`.

---

## 3. Exactness & Error Classification

Every transformation is assigned an exactness classification:
- `EXACT`: Bitwise identity ($y_{\text{transformed}} \equiv y_{\text{reference}}$) across all test vectors; $FP = 0, FN = 0$.
- `NUMERICALLY_APPROXIMATE`: Maximum absolute error $\|y_{\text{trans}} - y_{\text{ref}}\|_\infty \le \epsilon_{\text{abs}}$ and relative error $\frac{\|y_{\text{trans}} - y_{\text{ref}}\|}{\|y_{\text{ref}}\|} \le \epsilon_{\text{rel}} \le \text{tolerance}$.
- `HEURISTIC`: Error exceeds rigorous bounds or depends on statistical distribution.
- `INVALID`: Semantic mismatch or catastrophic failure.

---

## 4. Standalone Target Code Generation

The compiler includes an AST-based target code generator (`TargetCodeGenerator`) that emits standalone, human-readable, executable Python files containing:
1. `precompute_shared_state()`: Evaluates $\mathcal{G}_{\text{shared}}$ once and stores intermediate values in contiguous arrays / precomputed structures.
2. `evaluate_instance_residual(cand_input, shared_state)`: Evaluates $\mathcal{G}_{\text{residual}, i}$ using the precomputed state.
3. `evaluate_ensemble_transformed(candidates)`: Orchestrates the batch execution.
4. Independent execution benchmark harness: executes both original and generated code side-by-side to verify exact numerical equality and measure wall-clock runtimes.
