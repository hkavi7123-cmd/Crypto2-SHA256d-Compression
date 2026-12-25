# ENTROPY-IR & ACCOUNTING ENGINE — STAGE 1 EXECUTION PLAN

**Stage:** QUANTUM-WORK / Computational Compression — Stage 1  
**Date:** 2026-09-27  
**Objective:** Construct an uncheatable, domain-agnostic intermediate representation (ENTROPY-IR) and multi-resource accounting engine to rigorously measure whether a proposed computational transformation actually reduces physical and algorithmic work.

---

## 1. Principles & Ground Rules

1. **Measurement Integrity First:** Stage 1 does not seek to prove a computational speedup; it builds the measuring apparatus.
2. **Distinguish Representation vs. Execution:** Fewer nodes in an execution graph does NOT imply fewer physical operations executed.
3. **Multi-Resource Cost Separation:** ALU operations, memory loads/stores, cache lookups, table construction, and verification overhead are tracked as independent vector dimensions, not collapsed into a single scalar prematurely.
4. **Strict Set-Union Deduplication:**
   $$\text{UniqueWork} = |(S_{\text{new}} \cup S_{\text{previous}}) \setminus S_{\text{previous}}|$$
5. **No Double Counting:** Re-identifying operations already credited in historical stages (e.g. Stage 10, Stage 13, Stage 14) or previous experiments yields $\Delta C = 0$.
6. **Rejection Rule:** Any transformation where $C_{\text{total}} \ge C_{\text{baseline}}$ is strictly classified as `NO_COMPUTATIONAL_REDUCTION` or `OVERHEAD_DOMINATED`.
7. **Control Workload Separation:** SHA-256d is included strictly as a high-entropy negative control adapter with authoritative baseline fixed at 3,346 canonical operations.

---

## 2. Implementation Milestones

### Milestone 1: Core ENTROPY-IR Data Model
- `entropy/operations.py`: Controlled atomic operation vocabulary (ADD, SUB, MUL, XOR, AND, OR, NOT, SHIFT, ROTATE, LOAD, STORE, etc.) with strict commutativity rules.
- `entropy/values.py`: Separation of operation identity from concrete computed value identity.
- `entropy/work_quantum.py`: Full $(\mathcal{I}, \mathcal{F}, \mathcal{O}, \Gamma)$ Work Quantum definition.
- `entropy/signatures.py`: Deterministic semantic signatures $\sigma(v)$ capturing operator, operand equivalence, constants, bit-width, signedness, and execution constraints.
- `entropy/dag.py`: Exact Work-DAG $G = (V, E)$ preserving data, control, and memory dependencies.

### Milestone 2: Multi-Resource Accounting & Memory Engine
- `entropy/resources.py`: Controlled resource categories (ALU, MEMORY, LOOKUP, CONSTRUCTION, VERIFICATION, CONTROL, TRANSFER).
- `entropy/ledger.py`: Multi-resource cost ledger and global set-union cross-experiment accounting.
- `entropy/memory.py`: Explicit memory traffic ledger (loads, stores, bytes, cache hierarchy levels: REGISTER, L1, L2, L3, DRAM, NOT_MEASURED).
- `entropy/energy.py`: Dual-mode energy model (Mode A: Measured [marked NOT_MEASURED if unavailable], Mode B: Reference Model with explicit configurable coefficients).

### Milestone 3: Metrics, Exactness, and Serialization
- `entropy/exactness.py`: Strict bitwise exactness validator for integer workloads, declared tolerance policy for floating point.
- `entropy/metrics.py`: Rigorous calculation of CCR (Computational Compression Ratio), Marginal Cost $\mu(N)$, and $C(N)/N$.
- `entropy/trace.py` & `entropy/serialization.py`: Deterministic machine-readable serialization format (JSON).

### Milestone 4: Minimal Validation Workloads
1. Workload 1: Scalar arithmetic $f(x) = (x + 7) \times 3$
2. Workload 2: Repeated subexpression $a = x + y; b = a \times 3; c = a \times 5$
3. Workload 3: Independent instances $f(x)$ vs $f(y)$ ($x \neq y$)
4. Workload 4: Commutative expression $x + y$ vs $y + x$
5. Workload 5: Non-commutative expression $x - y$ vs $y - x$
6. Workload 6: Memory workload (explicit LOAD/STORE operations)

### Milestone 5: Controlled Transformation & Control Adapters
- Synthetic compression test with known shared intermediate.
- Negative control with independent pseudo-random operations.
- SHA-256d control adapter validating historical 3,346 baseline.

### Milestone 6: Automated Test Suite & Audit
- Tests for all modules (`test_entropy_*.py`, `test_stage1.py`).
- Determinism verification (double-run exact equivalence).
- Generated artifacts in `artifacts/stage1/`.
