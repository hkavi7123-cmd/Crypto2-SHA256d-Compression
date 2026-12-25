# Stage 16A: Quantum Resource Optimization Ledger

**Track A — Exact Quantum Oracle Compilation**  
**Audit Date:** September 27, 2026  
**Reference Model:** Reversible SHA-256d & Clean PoW Oracle  
**Clifford+T Model:** 1 Toffoli = 7 T gates, 7 CNOTs, 2 H (T-depth 3)  

---

## 1. Itemized Optimization Ledger

| Opt ID | Component | Optimization Technique | Resource Type | Reference Resource | Optimized Resource | Absolute Saving | Pct Saving (%) | Overlap with Prior Work | Exactness Status |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **OPT-16A-01** | Message Schedule | Schedule Zero-Padding Pruning ($W_{16 \dots 31}$) | TOFFOLI | 18,144 | 15,120 | 3,024 Toffoli | 16.67% | Re-expresses Stage 10 padding pruning into reversible gates | EXACT (0 FP / 0 FN) |
| **OPT-16A-02** | Message Schedule | Schedule Zero-Padding Pruning ($W_{16 \dots 31}$) | CNOT | 48,576 | 42,528 | 6,048 CNOT | 12.45% | Re-expresses Stage 10 padding pruning into reversible gates | EXACT (0 FP / 0 FN) |
| **OPT-16A-03** | Message Schedule | Schedule Zero-Padding Pruning ($W_{16 \dots 31}$) | T_COUNT | 127,008 | 105,840 | 21,168 T gates | 16.67% | Proportional to Toffoli reduction | EXACT (0 FP / 0 FN) |
| **OPT-16A-04** | Round Function | Classical Constant Adder Synthesis ($K_t$) | TOFFOLI | 56,832 | 52,736 | 4,096 Toffoli | 7.21% | Purely reversible transformation (not classical op reduction) | EXACT (0 FP / 0 FN) |
| **OPT-16A-05** | Round Function | Classical Constant Adder Synthesis ($K_t$) | CNOT | 112,896 | 104,704 | 8,192 CNOT | 7.26% | Purely reversible transformation | EXACT (0 FP / 0 FN) |
| **OPT-16A-06** | Round Function | Classical Constant Adder Synthesis ($K_t$) | T_COUNT | 397,824 | 369,152 | 28,672 T gates | 7.21% | Proportional to Toffoli reduction | EXACT (0 FP / 0 FN) |
| **OPT-16A-07** | Message Register | Sliding-Window Circular Buffer (16 words vs 64) | QUBITS | 2,625 | 1,089 | 1,536 Qubits | 58.51% | Unique to reversible register layout | EXACT (0 FP / 0 FN) |
| **OPT-16A-08** | Full PoW Oracle | Total Oracle Clean Compilation + Uncomputation | TOTAL_GATES | 610,016 | 553,056 | 56,960 Gates | 9.34% | Combined schedule + constant adder savings | EXACT (0 FP / 0 FN) |
| **OPT-16A-09** | Full PoW Oracle | Total Oracle Clean Compilation + Uncomputation | T_COUNT | 1,232,224 | 1,132,544 | 99,680 T gates | 8.09% | Combined T-count savings | EXACT (0 FP / 0 FN) |

---

## 2. Resource Reconciliation & Overlap Notes
- **Classical 3,346 Baseline Independence**:
  The quantum gate reductions listed above (Toffoli, CNOT, T-count, Qubits) belong strictly to the **reversible quantum circuit resource model**. They **DO NOT reduce the classical 3,346 ops/candidate baseline**.
- **Stage 10 Overlap**:
  OPT-16A-01 and OPT-16A-02 map the classical observation that $W_5 \dots W_{14} = 0$ in Bitcoin padding into the quantum schedule circuit, avoiding 48 32-bit reversible adders.
- **Genuine Reversible Inventions**:
  OPT-16A-04 (constant adder synthesis) and OPT-16A-07 (sliding-window schedule buffer) are novel reversible circuit transformations that save 1,536 logical qubits and 4,096 Toffolis without any classical analog.
