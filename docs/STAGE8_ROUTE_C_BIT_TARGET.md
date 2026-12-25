# STAGE 8 — ROUTE C: BIT-SLICED TARGET PREDICATE AND DEPENDENCY CONES

## 1. Objective and Hypothesis

Route C investigated whether bit-sliced evaluation restricted to the most significant output bits (e.g. bit 31 of $H_7$) could prune the evaluation of unused intermediate state bits.

---

## 2. Backward Dependency Cone Analysis

Starting from bit 31 of $e_{61}$ (which directly determines the MSB of $H_7$), we traced the required input bit dependency cone backward through preceding compression rounds.

At round $r$:
$$e_r = (d_{r-1} + T_{1,r-1}) \bmod 2^{32}$$
Bit $k$ of the sum depends on bits $0 \dots k$ of $d_{r-1}$ and $T_{1,r-1}$.
Furthermore, $T_{1,r-1} = h_{r-1} + \Sigma_1(e_{r-1}) + \text{Ch}(e_{r-1}, f_{r-1}, g_{r-1}) + K_{r-1} + W_{r-1}$.
Due to rotations in $\Sigma_1$:
$$\Sigma_1(e) = \text{ROTR}^6(e) \oplus \text{ROTR}^{11}(e) \oplus \text{ROTR}^{25}(e)$$
Bit $b$ of $T_{1,r-1}$ depends on bits $(b+6)\bmod 32, (b+11)\bmod 32, (b+25)\bmod 32$ of $e_{r-1}$.
Carries from bit 0 to bit $k$ cause dependencies to span all bit positions $0 \dots 31$ of $e_{r-1}, f_{r-1}, g_{r-1}, h_{r-1}$.

---

## 3. Measured Cone Expansion

Using [bit_dependency.py](file:///d:/crypto2/stage8/route_c_bit_target/bit_dependency.py):

| Backward Step | Compression Round | Active State Bits in Cone | % of Total State (256 bits) |
| :---: | :---: | :---: | :---: |
| **0** | Round 61 | 1 | 0.39% |
| **1** | Round 60 | 64 | 25.0% |
| **2** | Round 59 | 192 | 75.0% |
| **3** | Round 58 | 256 | 99.2% |
| **4** | Round 57 | **256** | **100.0% (Cone Saturation)** |
| **5** | Round 56 | 256 | 100.0% |

Within only 4 backward steps (by round 57), the dependency cone for a **single output bit** expands to engulf 100% of all 256 state bits.

---

## 4. Evaluation and Kill Decision

- **Status**: **KILLED**
- **Failure Cause**: Rapid cross-word diffusion and bit rotations saturate the dependency cone to 100% of all state bits within 4 rounds.
- **Conclusion**: Bit-sliced evaluation cannot prune intermediate state words prior to round 58. Evaluating the full 256-bit state is strictly required.
