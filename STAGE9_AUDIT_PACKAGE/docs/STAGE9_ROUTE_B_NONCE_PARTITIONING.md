# STAGE 9 — ROUTE B: NONCE-DOMAIN PARTITIONING

## 1. Executive Summary & Objective

Route B investigated exact mathematical partitioning of the 32-bit nonce domain into contiguous regions $R = [a, b]$.
Instead of sequentially evaluating $n = 0, 1, 2, \dots, 2^{32}-1$, the objective was to determine whether intervals of nonces can be classified collectively as:
- $\texttt{ALL\_ACCEPT}$: Every nonce in $R$ satisfies $P(n) = 1$
- $\texttt{ALL\_REJECT}$: Every nonce in $R$ satisfies $P(n) = 0$
- $\texttt{UNKNOWN}$: Region cannot be certified; fall back to individual evaluation

The method was required to be 100% exact (no probabilistic bounds, no false positives, no false negatives).

### Conclusion & Classification
$$\boxed{\mathbf{ROUTE\ B:\ KILLED}}$$
**Fatal Failure Mechanism**: Rapid interval bound collapse under ARX cryptographic diffusion. Across all tested interval widths $2^k$ ($k \in [1, 16]$), the 3-valued bitmask interval bounds on the SHA-256 state collapse to 100% uncertainty ($U = 32$ unknown bits per word) by round 8. The certificate success rate is strictly **0.000%**, yielding a net slowdown due to certificate overhead ($G < 1.000\times$).

---

## 2. Mathematical Formulation & Certificate Derivation

Let a region $R$ be defined by a prefix of $32 - k$ fixed bits and $k$ free low-order bits ($|R| = 2^k$ nonces):
$$R = [base, base + 2^k - 1]$$
We define the exact 3-valued bitmask interval for a 32-bit word $X$:
$$\mathcal{I}(X) = (\mathbf{Z}, \mathbf{O})$$
where $\mathbf{Z} \in \{0, 1\}^{32}$ denotes bits proven to be identically 0 across all elements in $R$, and $\mathbf{O} \in \{0, 1\}^{32}$ denotes bits proven to be identically 1 across all elements in $R$.
The number of unknown bits is:
$$U(\mathcal{I}) = 32 - \text{popcount}(\mathbf{Z} \vee \mathbf{O})$$

We derived exact arithmetic and Boolean transfer functions:
1. **Bitwise Operations**:
   $$\mathbf{Z}(X \oplus Y) = (\mathbf{O}_X \wedge \mathbf{O}_Y) \vee (\mathbf{Z}_X \wedge \mathbf{Z}_Y)$$
   $$\mathbf{O}(X \oplus Y) = (\mathbf{O}_X \wedge \mathbf{Z}_Y) \vee (\mathbf{Z}_X \wedge \mathbf{O}_Y)$$
2. **Cyclic Rotations**:
   $$\mathbf{Z}(\text{rotr}(X, n)) = \text{rotr}(\mathbf{Z}_X, n), \quad \mathbf{O}(\text{rotr}(X, n)) = \text{rotr}(\mathbf{O}_X, n)$$
3. **Modular Addition ($X + Y \pmod{2^{32}}$)**:
   Propagated with sound bit-level carry intervals $(c_0, c_1)$ from bit 0 to bit 31.

A region $R$ receives an $\texttt{ALL\_REJECT}$ certificate for difficulty $T$ requiring $H_7 \text{ high bits} = 0$ if and only if:
$$(\mathbf{O}_{H_7} \wedge \text{TargetMask}) \ne 0$$

---

## 3. Empirical Experimental Results

We evaluated 200 random regions for each width $2^k$ ($k \in \{1, 2, 4, 8, 16\}$) on historical Bitcoin headers ([stage9/route_b_partitioning/nonce_partitioning.py](file:///d:/crypto2/stage9/route_b_partitioning/nonce_partitioning.py)):

| Region Exponent ($k$) | Region Size ($2^k$) | Samples Tested | $\texttt{ALL\_REJECT}$ Certs | $\texttt{ALL\_ACCEPT}$ Certs | Certificate Success Rate | Average Bound Collapse Round | Net Gain vs Baseline |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **$k = 1$** | 2 nonces | 200 | 0 | 0 | **0.000%** | Round 8.71 | **0.9313×** |
| **$k = 2$** | 4 nonces | 200 | 0 | 0 | **0.000%** | Round 8.49 | **0.9653×** |
| **$k = 4$** | 16 nonces | 200 | 0 | 0 | **0.000%** | Round 8.07 | **0.9915×** |
| **$k = 8$** | 256 nonces | 200 | 0 | 0 | **0.000%** | Round 8.00 | **0.9995×** |
| **$k = 16$** | 65,536 nonces | 200 | 0 | 0 | **0.000%** | Round 8.00 | **0.9999×** |

### Key Observations
1. **Uncertainty Saturation at Round 8**: Even for the minimal possible non-trivial interval ($k=1$, two adjacent nonces differing by 1 bit), the 1-bit input difference expands through $\Sigma_0$ and $\Sigma_1$ into all 32 bits by round 8.
2. **Zero Evaluations Avoided**: Because 100% of regions are classified as $\texttt{UNKNOWN}$, every single candidate must still be evaluated individually.
3. **Net Penalty**: The certificate generation cost ($\approx 480$ operations per region) is purely additive overhead, reducing overall throughput.

---

## 4. Fundamental Operation Accounting

- **Baseline Cost**: $3540 \times 2^k$ operations per region.
- **Partitioned Cost**: $C_{\text{cert}} + 3540 \times 2^k = 480 + 3540 \times 2^k$ operations.
- **Fundamental Gain**:
  $$G = \frac{3540 \times 2^k}{480 + 3540 \times 2^k} < 1.0000\times$$
- **Net Algorithmic Gain**: **0.0000×** (Killed).
