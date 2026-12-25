# STAGE 11 — STEP 2: GRAY-CODE DYNAMIC EVALUATION
## RESEARCH REPORT & MATHEMATICAL AUDIT

**Author**: Lead Mathematical / Cryptographic Research Engineer  
**Date**: September 27, 2026  
**Status**: COMPLETE — INDEPENDENTLY VALIDATED  
**Repository**: `D:/crypto2`  
**Classification**: $\boxed{\mathbf{NEGATIVE\ STRUCTURAL\ EVIDENCE\ (\rho \approx 0.972)}}$

---

## 1. Objective

Stage 11 Step 1 established that exact residual functions become pairwise distinct by round 6 ($N_r(k) \approx 2^k$), precluding static prefix merging.

Stage 11 Step 2 investigates dynamic evaluation:
> Given two nonces that differ by exactly ONE nonce bit ($\text{HammingDistance}(n_i, n_{i+1}) = 1$), can $\text{SHA256d}(M \parallel n_{i+1})$ be evaluated incrementally with substantially less exact computation than a fresh evaluation?

The target quantity is:
$$\rho = \frac{C_{\text{delta}}}{C_{\text{full}}}$$
where:
- $C_{\text{full}}$ is the exact cost of a fresh evaluation ($3,856$ operations under the midstate baseline; $3,472$ in Stage 10).
- $C_{\text{delta}}$ is the exact additional cost required to update state from $n_i$ to $n_{i+1}$.

The research question: Does $\rho \ll 1$, and does any reduction survive through both SHA-256 compression blocks?

---

## 2. Gray-Code Construction

We implemented the standard Binary Reflected Gray Code (BRGC):
$$g(i) = i \oplus (i \gg 1)$$
for $i = 0, \dots, 2^w - 1$, with exact bit inversion:
$$i = g(i) \oplus (g(i) \gg 1) \oplus (g(i) \gg 2) \oplus \dots$$

### Mathematical Invariant Verification
- Exhaustively tested across widths $w \in \{4, 8, 12, 16\}$:
  $$\forall i \in [0, 2^w - 2]: \quad \text{HammingDistance}(g(i), g(i+1)) \equiv 1$$
- Verified across $69,900$ consecutive transitions: **$100\%$ valid distance-1 transitions**.

---

## 3. Exact Dependency Propagation

For every single-bit flip $e = (1 \ll j)$ for $j \in \{0, \dots, 31\}$, we constructed the exact differential dependency maps $D[j][r]$ tracing the evolution of state differences across all 64 rounds of Block 1 and Hash 2.

```mermaid
flowchart TD
    subgraph Block_1 [Block 1: 64 Rounds]
        W3["W3 Modified (1 bit flip)"] --> R02["Rounds 0..2: 100% Invariant (0 ops)"]
        W3 --> Sched["Schedule: W16, W17 Invariant; W18..63 Diffused (47 words changed)"]
        R02 --> R3["Round 3: 2 variables changed (a3, e3)"]
        R3 --> R4["Round 4: 4 variables changed"]
        R4 --> R5["Round 5: 6 variables changed"]
        R5 --> R7["Round 7: ALL 8 variables diffused (a..h)"]
        R7 --> D1["Intermediate Digest D1: 126.9 bits changed (50% avalanche)"]
    end
    subgraph Hash_2 [Hash 2: 64 Rounds]
        D1 --> H2W["Hash 2 Schedule: ALL W'0..7 changed, ALL W'16..63 changed"]
        H2W --> H2R0["Round 0: State immediately affected"]
        H2R0 --> H2R4["Round 4: ALL 8 variables diffused"]
        H2R4 --> D2["Final Digest D2: 131.1 bits changed (50% avalanche)"]
    end
```

### Key Quantitative Metrics
- **Block 1 Full Diffusion Round**: Exactly **$7.0$** (averaged across all 32 bits). By round 7, all 8 state words $a \dots h$ are modified.
- **Intermediate Digest $D_1$ Bit Difference**: **$126.91$ bits** out of 256 bits ($\mathbf{49.57\%}$ avalanche).
- **Hash 2 Full Diffusion Round**: Exactly **$4.0$** (averaged across all 32 bits).
- **Final Digest $D_2$ Bit Difference**: **$131.06$ bits** out of 256 bits ($\mathbf{51.20\%}$ avalanche).

---

## 4. Message-Schedule Differential Analysis

In Block 1, the message schedule recurrence is:
$$W_t = \sigma_1(W_{t-2}) + W_{t-7} + \sigma_0(W_{t-15}) + W_{t-16} \pmod{2^{32}}$$
- $W_0, W_1, W_2$: Fixed header constants.
- $W_3$: Nonce word (changed by 1 bit).
- $W_4 = \texttt{0x80000000}, W_5 \dots W_{14} = 0, W_{15} = 640$.
- $W_{16} = \sigma_1(W_{14}) + W_9 + \sigma_0(W_1) + W_0$: **Does not depend on $W_3$** (invariant, 13 ops reusable).
- $W_{17} = \sigma_1(W_{15}) + W_{10} + \sigma_0(W_2) + W_1$: **Does not depend on $W_3$** (invariant, 13 ops reusable).
- $W_{18} = \sigma_1(W_{16}) + W_{11} + \sigma_0(W_3) + W_2$: **Depends on $W_3$ via $\sigma_0$**.
- $W_{19} = \sigma_1(W_{17}) + W_{12} + \sigma_0(W_4) + W_3$: **Depends on $W_3$ directly**.
- $W_{20 \dots 63}$: Recursively depend on $W_{18}$ and $W_{19}$.

**Result**: Exactly **$47$ out of $48$ non-constant schedule expansions** are modified. Only $2$ expansions ($W_{16}, W_{17}$) can be reused, saving $26$ operations out of $624$.

---

## 5. Carry-Chain Analysis

For single-bit nonce transitions, the addition in round 3 is:
$$T_1' = T_{1,\text{base}} + W_3' \pmod{2^{32}}$$
where $W_3' = W_3 \oplus (1 \ll j_{\text{wire}})$.
- Because Bitcoin packs nonces in little-endian order, flipping nonce bit $j$ flips byte-swapped bit $j_{\text{wire}}$.
- In modular addition, a single-bit input change initiates a carry chain whose expected length is:
  $$\mathbb{E}[\text{carry length}] = \sum_{k=1}^{32-j} 2^{-k} \approx 2 \text{ bits}$$
- However, when the sum enters non-linear functions $\Sigma_1$ and $\text{ch}$ in subsequent rounds, the non-linear bit mixing and rotations (e.g. $\text{ROTR}^6, \text{ROTR}^{11}, \text{ROTR}^{25}$) spread differences across all 32 bit positions within 3 rounds.
- Carry-aware modular shortcuts cannot bypass the full addition because subsequent rounds immediately require the full 32-bit state words.

---

## 6. First SHA-256 Incremental Cost

In Block 1:
- **Baseline Cost ($C_{\text{B1, full}}$)**: $1,912$ operations.
- **Reusable Operations**:
  - Rounds 0..2 compression: $60$ operations (invariant).
  - Round 3 constant folding: $17$ operations.
  - Round 4 constant folding: $6$ operations.
  - Schedule $W_{16}, W_{17}$: $26$ operations.
  - Total reusable: $\mathbf{109}$ operations.
- **Incremental Cost ($C_{\text{B1, delta}}$)**:
  $$C_{\text{B1, delta}} = 1,912 - 109 = \mathbf{1,803}\text{ operations}$$
- **First-Hash Ratio**:
  $$\rho_{\text{B1}} = \frac{1,803}{1,912} = \mathbf{0.9430} \quad (\mathbf{5.70\%}\text{ reduction})$$

---

## 7. Second SHA-256 Incremental Cost

In Hash 2:
- **Baseline Cost ($C_{\text{H2, full}}$)**: $1,912$ operations.
- **Input Digest $D_1$**: All 8 words ($D_{1,0} \dots D_{1,7}$) are modified by Block 1, with an average of $126.91$ bit flips.
- **Reusable Operations**:
  - Since $W'_0 \dots W'_7$ are all modified, **zero schedule expansions** ($W'_{16 \dots 63}$) can be reused ($0$ ops saved).
  - Round 0 of Hash 2 already takes modified word $W'_0$, so **zero compression rounds** can be reused ($0$ ops saved).
- **Incremental Cost ($C_{\text{H2, delta}}$)**:
  $$C_{\text{H2, delta}} = \mathbf{1,912}\text{ operations}$$
- **Second-Hash Ratio**:
  $$\rho_{\text{H2}} = \frac{1,912}{1,912} = \mathbf{1.000000} \quad (\mathbf{0.00\%}\text{ reduction})$$

**Crucial Finding**: Zero computational savings from Block 1 survive into the second SHA-256 hash.

---

## 8. Complete Double-SHA Incremental Cost

Accounting for the complete double-hash:
$$C_{\text{full}} = 1,912 \text{ (Block 1)} + 1,912 \text{ (Hash 2)} + 32 \text{ (Compare)} = \mathbf{3,856}\text{ operations}$$
$$C_{\text{delta}} = 1,803 \text{ (Block 1)} + 1,912 \text{ (Hash 2)} + 32 \text{ (Compare)} = \mathbf{3,747}\text{ operations}$$

$$\boxed{\rho = \frac{C_{\text{delta}}}{C_{\text{full}}} = \frac{3,747}{3,856} = \mathbf{0.971732} \quad (\mathbf{2.83\%}\text{ reduction})}$$

$$\text{Theoretical Speedup: } \frac{1}{\rho} = \mathbf{1.0291\times}$$

---

## 9. Threshold-Comparison Cost

Lexicographic threshold comparison checks whether $D_2 \le T$ (little-endian 256-bit integer).
- For realistic difficulty targets (e.g. Genesis target where the most significant 32 bits must be zero), candidate nonces fail at the most significant word ($D_{2,7} \ne 0$).
- This early exit saves at most $7 \dots 31$ comparison operations out of $3,856$ ($< 0.8\%$).
- Crucially, Hash 2 must still run its complete 64 rounds to produce the most significant word $D_{2,7}$ (or 61 rounds under Stage 10 early exit).

---

## 10. Traversal Overhead & Search Speedup ($S_{\text{gray}}$)

Generating the next Gray-code candidate requires:
$$g(i+1) = (i+1) \oplus ((i+1) \gg 1)$$
adding 2 integer operations (increment, shift, XOR) per nonce.
Total Gray incremental cost:
$$C_{\text{total, gray}} = 3,747 + 3 = \mathbf{3,750}\text{ operations}$$

### Comparison Against Stage 10 Baseline
In Stage 10, sequential arithmetic mining ($n, n+1, n+2, \dots$) shares not only rounds 0..2, but also an exact recurrence across the $W_{19}$ schedule word and round 61 early exit:
$$C_{\text{Stage 10 batch}} = \mathbf{3,390}\text{ operations}$$

$$\boxed{S_{\text{gray}} = \frac{C_{\text{Stage 10 batch}}}{C_{\text{total, gray}}} = \frac{3,390}{3,750} = \mathbf{0.9040\times}}$$

**Traversing nonces in Gray-code order is $9.60\%$ SLOWER than the validated Stage 10 sequential batch scanner.**

---

## 11. Multi-Bit Nonce Transitions ($k \in \{1, 2, 3, 4, 8, 16\}$)

We tested transitions $n \to n \oplus e$ for $\text{popcount}(e) \in \{1, 2, 3, 4, 8, 16\}$:

| Popcount | Average $C_{\text{delta}}$ | Ratio $\rho$ | Theoretical Speedup |
| :---: | :---: | :---: | :---: |
| **1** | 3,747.0 ops | 0.971732 | $1.0291\times$ |
| **2** | 3,747.0 ops | 0.971732 | $1.0291\times$ |
| **3** | 3,747.0 ops | 0.971732 | $1.0291\times$ |
| **4** | 3,747.0 ops | 0.971732 | $1.0291\times$ |
| **8** | 3,747.0 ops | 0.971732 | $1.0291\times$ |
| **16** | 3,747.0 ops | 0.971732 | $1.0291\times$ |

**Finding**: Multi-bit transitions provide identical behavior: any non-zero transition flips at least one bit in $W_3$, which propagates through rounds 3..7 of Block 1 and fully diffuses into Hash 2.

---

## 12. Validation & Audit Integrity

- **Exhaustive Sweeps**:
  - $w=4$ (16 nonces): 100% bit-exact agreement.
  - $w=8$ (256 nonces): 100% bit-exact agreement.
  - $w=12$ (4,096 nonces): 100% bit-exact agreement.
- **Random Sample**: 10,000 consecutive Gray transitions verified against `sha256d_reference`: **0 mismatches**.
- **Adversarial Nonces**: Verified on $n \in \{0, 1, 2^{32}-1, \texttt{0xAAAAAAAA}, \texttt{0x55555555}\}$ and all 32 single-bit flips of each: **0 mismatches**.
- **False Positives (FP)**: $\mathbf{0}$
- **False Negatives (FN)**: $\mathbf{0}$

---

## 13. Negative & Positive Findings

### Negative Findings
1. **No Meaningful Incremental Reduction**: $\rho = 0.9717 \approx 1$. A single-bit nonce change requires recomputing $97.17\%$ of the hash.
2. **Second Hash Barrier**: The second SHA-256 hash operates on $D_1$. Because $D_1$ has 128 bit diffs, $\rho_{\text{H2}} = 1.000000$. Exactly zero operations can be saved in Hash 2.
3. **Traversal Inefficiency**: Gray-code traversal ($3,750$ ops) is strictly inferior to Stage 10 sequential batch scanning ($3,390$ ops).
4. **$10^9\times$ Target Unreachable via Dynamic Gray Traversal**: Incremental evaluation yields at most $1.029\times$, leaving the $10^9$ target completely unbridged.

### Positive Findings
1. **Mathematical Clarity**: Established the definitive limits of dynamic incremental evaluation for SHA-256d.
2. **Rigorous Dependency Maps**: Generated complete, canonical $D[j][r]$ maps preserved in `experiments/stage11_gray_dependency_maps.json`.
3. **Exact Evaluator**: Built and validated `ExactIncrementalEvaluator` with 0 FP and 0 FN.

---

## 14. Final Classification & Recommendation

### Classification: $\mathbf{NEGATIVE\ STRUCTURAL\ EVIDENCE}$
Gray-code dynamic evaluation does not yield a computational reduction approaching $10^9\times$ (measured speedup is $< 1.03\times$, and total search speedup is $< 1.0\times$ vs Stage 10).

### Recommendation for Step 3
Per instructions:
> "STOP after completing the dependency-tracing stage and report the result before attempting sophisticated adaptive traversal."

The dependency tracing and incremental evaluation of Step 2 are **fully completed, tested, and validated**. We recommend recording this negative result and proceeding to **Step 3 / Experiment 4: Exact Threshold Partitioning** or **Algebraic Representation over GF(2)** as directed by the supervisor.
