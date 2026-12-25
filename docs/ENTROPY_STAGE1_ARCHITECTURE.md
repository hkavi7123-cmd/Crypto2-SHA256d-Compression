# ENTROPY-IR & ACCOUNTING ENGINE — SYSTEM ARCHITECTURE SPECIFICATION

**System:** ENTROPY-IR (Energy-aware Transformation and Reuse Optimization for Parallel Hardware - Intermediate Representation)  
**Version:** 1.0 (Stage 1 Core)  
**Domain:** Domain-Agnostic Exact Computational Accounting

---

## 1. Architectural Overview

```
                      +----------------------------------+
                      |         Target Workload          |
                      +-----------------+----------------+
                                        |
                                        v
                      +-----------------+----------------+
                      |       Execution Tracing          |
                      |  - Captures atomic state steps   |
                      |  - Tracks values, types, bounds  |
                      +-----------------+----------------+
                                        |
                                        v
                      +-----------------+----------------+
                      |    Work Quantum Synthesis (WQ)   |
                      |    WQ = (I, F, O, Gamma)         |
                      +-----------------+----------------+
                                        |
                                        v
                      +-----------------+----------------+
                      |        Exact Work-DAG G=(V,E)    |
                      |  - Explicit data/control edges   |
                      |  - Memory ordering constraints   |
                      +-----------------+----------------+
                                        |
                 +----------------------+----------------------+
                 |                                             |
                 v                                             v
+----------------+----------------+           +----------------+----------------+
|  Semantic Signature Engine       |           |   Multi-Resource Cost Ledger    |
|  sigma(v) modulo commutativity   |           |  - Vector: ALU, Memory, Lookup, |
|  Deterministic ID generation     |           |    Construction, Verification   |
+----------------+----------------+           +----------------+----------------+
                 |                                             |
                 +----------------------+----------------------+
                                        |
                                        v
                      +-----------------+----------------+
                      |    Set-Union Accounting Engine   |
                      |    |(S_new U S_prev) \ S_prev|   |
                      +-----------------+----------------+
                                        |
                                        v
                      +-----------------+----------------+
                      |  Exactness & Reduction Gate      |
                      |  - FP=0, FN=0, Diff=0            |
                      |  - C_total < C_baseline rule     |
                      +-----------------+----------------+
                                        |
                                        v
                      +-----------------+----------------+
                      | Final Accounting Artifacts & CCR |
                      +----------------------------------+
```

---

## 2. Core Mathematical Data Structures

### 2.1 Value Identity vs. Operation Identity
To prevent false equivalences, the architecture explicitly distinguishes:
1. **ValueID:** Unique identifier for an immutable data element in an execution trajectory ($V_i$).
2. **OperationID:** Identifier for an invocation of an atomic transformation ($O_j$).
3. **SemanticSignature ($\sigma$):** Equivalence class key representing an atomic operation's functional semantics:
   $$\sigma(v) = \Big(\text{Op}, \text{SortedInputs if Commutative else InOrderInputs}, \text{Constants}, \text{BitWidth}, \text{Type}, \Gamma\Big)$$

### 2.2 Work Quantum Tuple
$$\text{WQ} = (\mathcal{I}, \mathcal{F}, \mathcal{O}, \Gamma)$$
- $\mathcal{I}$: Input Value references $[V_{in, 1}, V_{in, 2}, \dots]$ with concrete runtime values.
- $\mathcal{F}$: Atomic operator $\in \Omega$ with formal semantics.
- $\mathcal{O}$: Output Value reference $V_{out}$ with concrete runtime value.
- $\Gamma$: Resource & execution metadata:
  $$\Gamma = \Big(\text{ResourceCategory}, \text{Cost}, \text{Depth}, \text{MemoryEffect}, \text{Commutative}, \text{Provenance}\Big)$$

---

## 3. Atomic Operation Vocabulary ($\Omega$)

The atomic vocabulary is controlled and strictly typed:

| Category | Operations | Commutative? | Default Canonical Cost (Ops) |
| :--- | :--- | :---: | :---: |
| **Integer Arithmetic** | `ADD`, `SUB`, `MUL`, `DIV`, `MOD` | `ADD`, `MUL` (Yes); `SUB`, `DIV`, `MOD` (No) | 1 |
| **Bitwise Logic** | `XOR`, `AND`, `OR`, `NOT` | `XOR`, `AND`, `OR` (Yes); `NOT` (Unary) | 1 |
| **Bit Manipulation** | `SHIFT_LEFT`, `SHIFT_RIGHT`, `ROTATE_LEFT`, `ROTATE_RIGHT` | Strictly No | 1 |
| **Comparison** | `EQ`, `NEQ`, `LT`, `LTE`, `GT`, `GTE` | `EQ`, `NEQ` (Yes); others require direction flip | 1 |
| **Memory** | `LOAD`, `STORE`, `ALLOCA` | Strictly No (Ordered) | 1 op + Memory bytes |
| **Control / Special** | `BRANCH`, `CALL`, `CONSTANT`, `INPUT`, `OUTPUT` | Strictly No | Variable |
| **Floating Point** | `FLOAT_ADD`, `FLOAT_MUL`, `FLOAT_FMA`, `FLOAT_DIV` | Special rules (Non-associative, commutative) | 1 to 4 |

---

## 4. Multi-Resource Accounting Vector

Every computational step generates a ledger entry across 7 distinct dimensions:
$$\mathbf{C} = \big(C_{\text{ALU}}, C_{\text{Memory}}, C_{\text{Lookup}}, C_{\text{Construction}}, C_{\text{Verification}}, C_{\text{Control}}, C_{\text{Transfer}}\big)$$

### 4.1 Memory Traffic Tracking
Memory traffic records:
- `loads_count`: Number of distinct read operations.
- `stores_count`: Number of distinct write operations.
- `bytes_read`: Total byte volume retrieved.
- `bytes_written`: Total byte volume committed.
- `cache_level`: Declared hierarchy level (`REGISTER`, `L1`, `L2`, `L3`, `DRAM`, or `NOT_MEASURED`).

### 4.2 Energy Model (Dual-Mode)
- **Mode A (Hardware Measured):** Populated only when physical instrumentation (RAPL, current sensor, power meter) is present. If unavailable, strictly marked `NOT_MEASURED`.
- **Mode B (Reference Model):** Configurable energy coefficients (e.g. 7nm FinFET standard reference: 0.05 pJ / 32-bit INT add, 640 pJ / DRAM access). Explicitly marked `reference_model = True`.

---

## 5. Set-Union Deduplication Engine

The deduplication engine maintains a persistent registry of all canonical semantic signatures $\Sigma_{\text{global}}$.
For an evaluation $k$ introducing operations $S_k$:
$$\text{NewWork}(S_k) = \big| (S_k \cup \Sigma_{\text{global}}) \setminus \Sigma_{\text{global}} \big|$$
$$\Sigma_{\text{global}} \leftarrow \Sigma_{\text{global}} \cup S_k$$
An operation whose signature $\sigma \in \Sigma_{\text{global}}$ is recorded as **Overlap / Reused Work** with **0 new algorithmic reduction**.
