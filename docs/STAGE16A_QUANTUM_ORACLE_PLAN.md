# Stage 16A — Reversible SHA-256d Circuit Construction and Structural Optimization
## Research and Execution Plan (Track A: Quantum Oracle Compilation)

### 1. Context & Project Baseline
- **Classical Audited Baseline**: 3,472 operations/candidate (Stage 10).
- **Current Verified Classical Record**: **3,346 effective operations/candidate** (Stage 10 + Stage 13 + Stage 14 combined audit).
- **Stage 15A Finding**: Exact MITM search reduction yielded NO REDUCTION ($G \le 0.965\times$).
- **Track A Scope**: **EXCLUSIVELY Quantum Oracle Compilation**.
  - No amplitude simulation.
  - No quantum-inspired optimizers.
  - No Grover iteration implementation.
  - No claims of breaking SHA-256, algebraic inversion, or physical quantum hardware.
  - Classical operations and quantum gate metrics are tracked under strictly independent resource accounting models.

---

### 2. Central Research Question
$$\boxed{\text{Can exact SHA-256d be represented and optimized as a reversible circuit without changing its function?}}$$
Specifically:
$$\text{Classical SHA-256d Computational Graph} \longrightarrow \text{Exact Reversible Circuit} \longrightarrow \text{Resource Analysis} \longrightarrow \text{Structural Optimization}$$

---

### 3. Reversible Circuit Resource Model
Every reversible circuit component will be measured against 12 explicit metrics:
1. **Logical Qubits**: Register size required for inputs, state, and outputs.
2. **Ancilla Qubits**: Helper qubits allocated for intermediate calculations.
3. **Total Gate Count**: Total reversible gates (NOT, CNOT, Toffoli).
4. **CNOT Count**: Count of reversible 2-qubit XOR / controlled-NOT gates.
5. **Toffoli Count**: Count of reversible 3-qubit controlled-controlled-NOT (AND/Toffoli) gates.
6. **Non-Clifford Gate Count**: Toffoli gates (each requiring non-Clifford resources in fault-tolerant quantum computing).
7. **T-count**: Standard decomposition of Toffoli in the Clifford+T basis (7 T gates per Toffoli without ancilla, or 4 T gates per Toffoli with 1 clean ancilla).
8. **T-depth**: Number of sequential T layers under optimal T-gate scheduling.
9. **Circuit Depth**: Total topological gate layers (critical path).
10. **Reversible Addition Count**: Exact count of 32-bit modular additions.
11. **Uncomputation Cost**: Gates and depth dedicated to erasing ancilla back to $|0\rangle$.
12. **Peak Live Ancilla Count**: Maximum concurrent dirty/clean ancillae active at any point.

---

### 4. Component Decomposition (A through M)
- **A. XOR**: In-place CNOT ($|a, b\rangle \to |a, a \oplus b\rangle$). Cost: 1 CNOT, 0 ancilla.
- **B. NOT**: Single-qubit Pauli-X gate ($|a\rangle \to |\neg a\rangle$). Cost: 1 X, 0 ancilla.
- **C. AND / Controlled Operations**: Toffoli gate ($|a, b, c\rangle \to |a, b, c \oplus (a \land b)\rangle$). Cost: 1 Toffoli (7 T, 7 CNOT).
- **D. Ch**: $\text{Ch}(x, y, z) = z \oplus (x \land (y \oplus z))$.
  - Standard construction: 2 CNOT, 1 Toffoli (with 1 clean ancilla), or out-of-place.
- **E. Maj**: $\text{Maj}(x, y, z) = (x \land y) \oplus (x \land z) \oplus (y \land z) = (x \land y) \oplus (z \land (x \oplus y))$.
  - Standard construction: 2 CNOT, 1 Toffoli, or Cuccaro majority gate MAJ.
- **F/G. ROTR / SHR**: Wire permutations and zero-line connections. Cost: 0 physical gates (wire relabeling) in logical circuit.
- **H. 32-bit Modular Addition ($\bmod 2^{32}$)**:
  - Variant 1: Out-of-place Ripple-Carry Adder (VBE / Barenco).
  - Variant 2: In-place Ripple-Carry Adder (Cuccaro / CDKM ripple-carry adder: $2n$ CNOT, $2n$ Toffoli, 1 ancilla).
  - Variant 3: Carry-Lookahead / Parallel Prefix Adder (Brent-Kung / Draper logarithmic depth).
- **I. Message Schedule**: $W_t = \sigma_1(W_{t-2}) + W_{t-7} + \sigma_0(W_{t-15}) + W_{t-16} \pmod{2^{32}}$ for $t \in [16, 63]$.
  - Tradeoff analysis: Fully materialized schedule (storing all 64 words, high qubits, low gate depth) vs. Recomputed/sliding-window schedule (recomputing words, low qubits, high gate depth).
- **J. Round Function**: $T_1 = h + \Sigma_1(e) + \text{Ch}(e,f,g) + K_t + W_t$, $T_2 = \Sigma_0(a) + \text{Maj}(a,b,c)$, state shifts.
- **K. Feed-Forward**: 8 32-bit modular additions adding round 63 state back to initial state.
- **L. First SHA-256**: Complete 64-round compression of Block 1 from Block 0 midstate.
- **M. Second SHA-256 (Hash 2)**: Complete 64-round compression of 32-byte digest + padding.

---

### 5. Execution Order & Protocol
1. **Reference Implementation**: Straightforward, auditable, fully reversible control circuit (`REVERSIBLE_REFERENCE`).
2. **Reversibility Testing**: Validate forward $\to$ reverse reconstruction on every primitive: $\text{Forward}(x) = y \implies \text{Reverse}(y) = x$.
3. **Classical Equivalence Validation**: Verify bit-for-bit exactness against trusted SHA-256d classical oracle across test vectors, Genesis block, Block 1, Block 2, boundary nonces, and 10,000 random nonces.
4. **Threshold Comparator ($H \le T$)**: Reversible 256-bit comparator testing $0\text{ FP} / 0\text{ FN}$.
5. **Structural Optimization**: Investigate ancilla reuse, carry-network optimization, sliding-window schedule reuse, and early-exit gating.
6. **Final Classification**: `SIGNIFICANT_QUANTUM_RESOURCE_REDUCTION`, `MODEST_QUANTUM_RESOURCE_REDUCTION`, `NO_QUANTUM_RESOURCE_REDUCTION`, or `INVALID`.
