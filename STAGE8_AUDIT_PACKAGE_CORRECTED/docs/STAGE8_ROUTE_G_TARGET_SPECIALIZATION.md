# STAGE 8 — ROUTE G: TARGET-SPECIFIC SPECIALIZATION

## 1. Objective and Premise

Route G established a formal taxonomy to distinguish between general SHA-256 circuit optimizations, Bitcoin double-SHA256 structural optimizations, and target-specific exact optimizations, and evaluated boundary target behaviors.

---

## 2. Optimization Taxonomy

| Optimization Class | Scope | Active Mechanism | Generality |
| :--- | :--- | :--- | :--- |
| **General SHA-256** | Any input, any message length, single or double hash | DRDP (Dual-Register Direct Pipeline), Balanced T1 adder tree, G4 whole-round algebraic operator | Universally valid for all SHA-256 applications |
| **Bitcoin Double-SHA256** | 80-byte header, double-SHA256 | Block 0 midstate precomputation, Hash 2 padding specialization ($W_8=0x80000000, W_{9..14}=0, W_{15}=0x100$) | Specific to Bitcoin/PoW double-hashing |
| **Target-Specific Exact** | Fixed difficulty target $T$ | Round-61 early exit ($e_{61} == 0xA41F32E7$ when $T_7=0$), Boundary short-circuits | Dependent on target requiring leading zero bits |

---

## 3. Boundary Target Analysis

Using [target_specialization.py](file:///d:/crypto2/stage8/route_g_target/target_specialization.py), boundary targets were evaluated:
1. **Target $T = 0$**:
   Since SHA-256 output is an unsigned 256-bit integer, $H < 0$ is mathematically unsatisfiable. The predicate evaluates to `False` in $O(1)$ operations with zero hash rounds.
2. **Target $T = 2^{256} - 1$**:
   $H < 2^{256}-1$ is satisfied by all $2^{256}-1$ values, requiring only checking if $H \ne \text{0xFF\dots FF}$.
3. **Bitcoin Difficulty 1 ($0x1d00ffff$)**:
   Target requires at least 32 leading zero bits. $T_7 = 0$ is strict, activating the Round-61 early exit with $99.99999998\%$ pruning efficiency.

---

## 4. Evaluation and Retention Status

- **Status**: **VERIFIED & RETAINED**
- **Conclusion**: Target specialization accurately separates universally valid speedups from domain-restricted pruning. Early rejection is mathematically sound for all targets where $T_7 = 0$.
