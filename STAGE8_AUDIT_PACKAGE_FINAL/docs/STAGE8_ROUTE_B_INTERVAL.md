# STAGE 8 — ROUTE B: EXACT INTERVAL PROPAGATION

## 1. Objective and Hypothesis

Route B investigated whether exact interval or known-bit bounds $[L_x, U_x]$ on intermediate SHA-256 state registers could certify target satisfaction or rejection ($U_H < T$ or $L_H \ge T$) significantly earlier than round 61.

---

## 2. Theoretical Analysis of Bound Degradation

Three primary algebraic mechanisms degrade interval precision in SHA-256:

### A. Modular Addition Carry Diffusion
When propagating bounds through addition modulo $2^{32}$:
$$(X + Y) \bmod 2^{32}$$
If the upper bound $U_X + U_Y \ge 2^{32}$ while $L_X + L_Y < 2^{32}$, the resulting set splits into two disjoint intervals:
$$[L_X + L_Y, 2^{32}-1] \cup [0, (U_X + U_Y) \bmod 2^{32}]$$
Any single bounding interval enclosing this set immediately expands to $[0, 2^{32}-1]$ (100% loss of precision).

### B. Bitwise Rotations (ROTR)
In 3-valued bit-level logic (0, 1, unknown), carry propagation introduces unknown bits at higher bit positions.
The rotation operators $\Sigma_0$ (shifts 2, 13, 22) and $\Sigma_1$ (shifts 6, 11, 25) rotate high-order unknown bits directly into low-order bit positions.
This cyclically diffuses bit-level uncertainty across all 32 bit lanes within a single round.

---

## 3. Experimental Tracking Across Rounds

Using [interval_propagation.py](file:///d:/crypto2/stage8/route_b_interval/interval_propagation.py), we tracked known-bit percentage starting with a known midstate and a single unknown 32-bit nonce in $W[3]$:

| Round | Total Known State Bits (out of 256) | Known Bit % | Can Certify Early? |
| :---: | :---: | :---: | :---: |
| **0** | 256 | 100.0% | No (Pre-nonce) |
| **1** | 256 | 100.0% | No (Pre-nonce) |
| **2** | 256 | 100.0% | No (Pre-nonce) |
| **3** | 224 | 87.5% | No (Nonce injected into $W[3]$) |
| **4** | 192 | 75.0% | No |
| **5** | 128 | 50.0% | No |
| **6** | 0 | **0.0%** | **No (Complete diffusion collapse)** |
| **7..64** | 0 | 0.0% | No |

---

## 4. Evaluation and Kill Decision

- **Status**: **KILLED**
- **Failure Cause**: Rapid avalanche effect and non-distributive modular addition carry diffusion cause known-bit intervals to collapse to $[0, 2^{32}-1]$ by round 6.
- **Conclusion**: Interval propagation cannot certify target acceptance or rejection before full state evaluation.
