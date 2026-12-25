# STAGE 10 — FAILED & REJECTED ROUTES LOG

**Author**: Antigravity Autonomous Research Agent  
**Date**: September 27, 2026  
**Repository**: `D:/crypto2`  

Per Section 19 of the Stage 10 Specification:
> "Record:
> - ROUTE
> - HYPOTHESIS
> - IMPLEMENTATION
> - EXACTNESS RESULT
> - MEASURED COST
> - WHY THE SPECIFIC CONSTRUCTION FAILED
> - NEXT DIFFERENT CONSTRUCTION"

---

## 1. Route G — Full Linear Byte-Sliced Tabulation

- **ROUTE**: ROUTE G (Exact Lookup / Tabulation Transformation)
- **HYPOTHESIS**: Decompose $\Sigma_0(x)$ into four 256-entry byte lookup tables ($T_0, T_1, T_2, T_3$) of 1 KB each to eliminate rotation and XOR instructions.
- **IMPLEMENTATION**: `stage10/route_g_tabulation.py` (`ByteSlicedSigma0Table`).
- **EXACTNESS RESULT**: EXACT (FP=0, FN=0; 50,000 trials matched ALU bit-for-bit).
- **MEASURED COST**:
  - Direct ALU: 3 rotations + 2 XORs = **5 operations**.
  - Byte Table: 3 shifts + 3 masks + 4 memory loads + 3 XORs = **13 operations**.
  - Penalty: **$2.6\times$ MORE operations**; wall-clock latency is slower due to memory loads.
- **WHY THE SPECIFIC CONSTRUCTION FAILED**: Byte indexing overhead (shifts and bitmasks) and memory load latency exceed the cost of modern CPU bitwise rotation instructions.
- **NEXT DIFFERENT CONSTRUCTION**: Replace full byte tables with microtables that tabulate small differential increments rather than absolute values (e.g. 3-entry sequential $\sigma_0$ microtable).

---

## 2. Route I — Software Carry-Save Redundant Coordinates

- **ROUTE**: ROUTE I (Cross-Round Reparameterization)
- **HYPOTHESIS**: Maintain state registers in carry-save form $(S, C)$ across rounds to eliminate carry propagation delays during modular additions.
- **IMPLEMENTATION**: `stage10/route_i_reparameterization.py`.
- **EXACTNESS RESULT**: EXACT (Represented numbers are mathematically identical).
- **MEASURED COST**:
  - Standard addition: 1 modular addition instruction = **1 operation**.
  - Software 3:2 CSA compressor: 2 XORs + 2 ANDs + 1 OR = **5 operations**.
  - Penalty: **$3.4\times$ to $5.0\times$ MORE operations** in software.
- **WHY THE SPECIFIC CONSTRUCTION FAILED**: Carry-save addition provides hardware advantages in ASICs (avoiding carry ripple delay), but in software on standard general-purpose CPUs, simulating bitwise carry-save compressors requires 5 separate instructions per addition stage.
- **NEXT DIFFERENT CONSTRUCTION**: Balanced associative re-association (DRDP) using native 32-bit addition instructions.

---

## 3. Route I — Rotated State Coordinate System

- **ROUTE**: ROUTE I (Cross-Round Reparameterization)
- **HYPOTHESIS**: Store state words pre-rotated: $e' = \text{ROTR}^6(e)$ to eliminate the primary rotation in $\Sigma_1(e)$.
- **IMPLEMENTATION**: `stage10/route_i_reparameterization.py`.
- **EXACTNESS RESULT**: EXACT.
- **MEASURED COST**: Net increase of **+64 operations** across the 64-round block.
- **WHY THE SPECIFIC CONSTRUCTION FAILED**: In each round update $e_{t+1} = d_t + T_{1,t}$, the newly computed word is in unrotated coordinates. Rotating the sum back into pre-rotated coordinates requires an explicit rotation instruction $\text{ROTR}^6(d + T_1)$ in every round, canceling any savings in $\Sigma_1$.
- **NEXT DIFFERENT CONSTRUCTION**: Deep partial evaluation of the first 4 rounds where coordinates are constant.

---

## 4. Route I — Fused Pre-Added State Coordinates

- **ROUTE**: ROUTE I (Cross-Round Reparameterization)
- **HYPOTHESIS**: Maintain pre-added state $E_t = e_t + (K_t + W_t)$ across rounds to eliminate round additions.
- **IMPLEMENTATION**: `stage10/route_i_reparameterization.py`.
- **EXACTNESS RESULT**: EXACT.
- **MEASURED COST**: Net change: **0 operations saved**.
- **WHY THE SPECIFIC CONSTRUCTION FAILED**: The non-linear functions $\Sigma_1(e)$ and $\text{Ch}(e, f, g)$ operate on $e$, not $E$. Because $\Sigma_1$ is non-linear over addition ($\Sigma_1(a+b) \ne \Sigma_1(a) + \Sigma_1(b)$), $e$ must be recovered via subtraction $e = E - (K_t + W_t)$ prior to evaluating $\Sigma_1$, canceling the saved addition.
- **NEXT DIFFERENT CONSTRUCTION**: Header-specific precomputation of round 3 and round 4 constants.

---

## 5. Route J — Addition-XOR Commutation Hypothesis

- **ROUTE**: ROUTE J (Discover a New Mathematical Identity)
- **HYPOTHESIS**: Conjecture that $(x + y) \oplus z \equiv (x \oplus z) + y \pmod{2^w}$.
- **IMPLEMENTATION**: `stage10/identity_search_engine.py` (`Add_XOR_Commutation_Hypothesis`).
- **EXACTNESS RESULT**: **FAILED** at Level 1 ($w=4$).
- **MEASURED COST**: N/A (Counterexample found immediately at $x=1, y=1, z=1$: $(1+1)\oplus 1 = 3 \ne (1\oplus 1)+1 = 1$).
- **WHY THE SPECIFIC CONSTRUCTION FAILED**: Modular addition carry propagation is non-linear over $(\mathbb{F}_2)^w$.
- **NEXT DIFFERENT CONSTRUCTION**: Proved MSB-specific commutation identity where carry propagation is truncated at bit 31: $(x + 2^{31}) \equiv x \oplus 2^{31} \pmod{2^{32}}$.

---

## 6. Route D — Pre-Round-61 Target Pruning

- **ROUTE**: ROUTE D (Target-Directed Computation)
- **HYPOTHESIS**: Construct a sound exact rejection certificate at round 59 or 60.
- **IMPLEMENTATION**: `stage10/route_d_target_directed.py`.
- **EXACTNESS RESULT**: **FAILED** (Produced false negatives $\text{FN} > 0$).
- **MEASURED COST**: N/A (Violates exactness requirement).
- **WHY THE SPECIFIC CONSTRUCTION FAILED**: In round 60, $e_{61} = d_{60} + T_{1,60}$. Because $d_{60}$ takes all $2^{32}$ values with equal probability, any attempt to certify without computing $d_{60}$ falsely rejects the unique predecessor state satisfying $d_{60} = \texttt{0xA41F32E7} - T_{1,60}$.
- **NEXT DIFFERENT CONSTRUCTION**: Retain Round 61 as the earliest provably sound exact rejection point ($e_{61} \ne \texttt{0xA41F32E7}$).
