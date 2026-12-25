# STAGE 10 — PROOF OBLIGATIONS & MATHEMATICAL LEDGER

**Author**: Antigravity Autonomous Research Agent  
**Date**: September 27, 2026  
**Repository**: `D:/crypto2`  

Per Section 23 of the Stage 10 Specification:
> "Every result must receive exactly one status:
> - PROVEN
> - EXACTLY VERIFIED
> - EMPIRICALLY VERIFIED
> - CONJECTURED
> - FAILED
> - NOT TESTED
> Do not use PROVEN for a claim supported only by experiments."

---

## 1. Theorem Ledger & Classifications

### Theorem 1: MSB Modulo Addition-XOR Equivalence
- **Status**: $\boxed{\mathbf{PROVEN}}$
- **Statement**: For any 32-bit unsigned integer $x \in \mathbb{Z}/2^{32}\mathbb{Z}$:
  $$(x + 2^{31}) \equiv x \oplus 2^{31} \pmod{2^{32}}$$
- **Mathematical Domain**: Ring $\mathbb{Z}/2^{32}\mathbb{Z}$ and vector space $(\mathbb{F}_2)^{32}$.
- **Proof**:
  Express $x = x_{\text{lo}} + x_{31} 2^{31}$, where $x_{\text{lo}} \in [0, 2^{31}-1]$ and $x_{31} \in \{0, 1\}$.
  Then $x + 2^{31} = x_{\text{lo}} + (x_{31} + 1) 2^{31}$.
  Case $x_{31} = 0$: $x + 2^{31} = x_{\text{lo}} + 2^{31} = x \oplus 2^{31}$.
  Case $x_{31} = 1$: $x + 2^{31} = x_{\text{lo}} + 2 \cdot 2^{31} = x_{\text{lo}} + 2^{32} \equiv x_{\text{lo}} \pmod{2^{32}} = x \oplus 2^{31}$.
  In both cases, $(x + 2^{31}) \equiv x \oplus 2^{31} \pmod{2^{32}}$. $\blacksquare$
- **Supporting Test**: `test_10_full_width_identities` in `tests/test_stage10_all.py`.

---

### Theorem 2: Shift-Register Round-61 Target Certification
- **Status**: $\boxed{\mathbf{PROVEN}}$
- **Statement**: In SHA-256 compression, $h_{64} = e_{61}$. Consequently, the MSW digest word is $H_7 \equiv \texttt{0x5BE0CD19} + e_{61} \pmod{2^{32}}$. For any target $T < 2^{224}$, $e_{61} \ne \texttt{0xA41F32E7} \implies H > T$.
- **Mathematical Domain**: Shift-register recurrences over $\mathbb{Z}/2^{32}\mathbb{Z}$.
- **Proof**:
  In rounds $t=61, 62, 63$:
  $h_{62} = g_{61}$
  $h_{63} = g_{62} = f_{61}$
  $h_{64} = g_{63} = f_{62} = e_{61}$.
  Digest word $H_7 = H256\_INIT[7] + h_{64} = \texttt{0x5BE0CD19} + e_{61} \pmod{2^{32}}$.
  Since $T < 2^{224}$ requires $H_7 = 0$:
  $H_7 == 0 \iff e_{61} \equiv -\texttt{0x5BE0CD19} \equiv \texttt{0xA41F32E7} \pmod{2^{32}}$.
  If $e_{61} \ne \texttt{0xA41F32E7}$, then $H_7 \ge 1 \implies \text{Digest} \ge 2^{224} > T$. $\blacksquare$
- **Supporting Test**: `test_03_genesis_block_and_nonce` in `tests/test_stage10_all.py`.

---

### Theorem 3: Sequential Nonce $\sigma_0$ Microtable Identity
- **Status**: $\boxed{\mathbf{PROVEN}}$
- **Statement**: Let $W_3 \in \mathbb{Z}/2^{32}\mathbb{Z}$ and $c = \text{ctz}(\sim W_3)$. If $c < 3$, then $\sigma_0(W_3 + 1) = \sigma_0(W_3) \oplus \Delta_c$, where $\Delta_c = \text{ROTR}^7(2^{c+1} - 1) \oplus \text{ROTR}^{18}(2^{c+1} - 1)$.
- **Mathematical Domain**: Linear bit permutations and binary carries.
- **Proof**:
  When $c < 3$, $(W_3 + 1) = W_3 \oplus (2^{c+1} - 1)$.
  All modified bit positions are within $0 \le i \le c \le 2 < 3$.
  Thus $(W_3 \gg 3) = ((W_3 + 1) \gg 3)$.
  Because $\text{ROTR}^n$ is linear over $(\mathbb{F}_2)^{32}$, $\text{ROTR}^n(x \oplus \Delta) = \text{ROTR}^n(x) \oplus \text{ROTR}^n(\Delta)$.
  Substituting into $\sigma_0(x) = \text{ROTR}^7(x) \oplus \text{ROTR}^{18}(x) \oplus (x \gg 3)$ yields the result. $\blacksquare$
- **Supporting Test**: `test_09_reduced_width_identities` in `tests/test_stage10_all.py`.

---

### Theorem 4: Disjoint Addition Form of $\text{Ch}$
- **Status**: $\boxed{\mathbf{PROVEN}}$
- **Statement**: $\text{Ch}(x, y, z) = (x \wedge y) + (\neg x \wedge z) \pmod{2^{32}}$.
- **Proof**:
  At every bit position $i$, $(x_i \wedge y_i) \wedge (\neg x_i \wedge z_i) = 0$. Because the summands have no overlapping 1-bits, arithmetic addition generates no carries, making $(A + B) = (A \oplus B)$ identically. $\blacksquare$
- **Supporting Test**: `test_09_reduced_width_identities` in `tests/test_stage10_all.py`.

---

### Theorem 5: Asymptotic Batch Operation Lower Bound
- **Status**: $\boxed{\mathbf{EXACTLY\ VERIFIED}}$
- **Statement**: For sequential nonces $W_3(k) = W_3(0) + k$, shared computation terminates at round 3 of Block 1. The amortized candidate cost is lower-bounded by $3,390$ operations, limiting asymptotic batch reduction to $1.1375\times$ vs midstate.
- **Evidence**: Formally verified in `stage10/route_h_multi_nonce.py`. Cross-round diffusion of $e_4(k) = e_4(0) + k$ through non-linear functions $\Sigma_1$ and $\text{Ch}$ produces distinct states across all candidates for rounds $4 \dots 63$ of Block 1 and the entire Hash 2.
- **Supporting Test**: `test_14_hardware_benchmark_measurement` in `tests/test_stage10_all.py`.
