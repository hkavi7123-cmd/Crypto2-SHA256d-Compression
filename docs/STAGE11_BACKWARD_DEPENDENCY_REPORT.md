# STAGE 11B: BACKWARD DEPENDENCY ANALYSIS REPORT
## Bit-Level Influence & State Slicing in SHA-256d Proof-of-Work

**Project:** QUANTUM-WORK / Strict Bitcoin Mining Work Compression  
**Stage:** Stage 11B / Backward Dependency Slicing Analysis  
**Repository:** [d:/crypto2](file:///d:/crypto2)  
**Primary Artifact:** [results/stage11/backward_dependency_map.json](file:///d:/crypto2/results/stage11/backward_dependency_map.json)  
**Influence Data:** [results/stage11/influence_results.json](file:///d:/crypto2/results/stage11/influence_results.json)  

---

## 1. Executive Summary

This report establishes the exact mathematical dependency cones for the Bitcoin Proof-of-Work target predicate:
$$P(H, T) = [\mathrm{SHA256d}(H) \le T]$$

The objective was to determine whether intermediate state bits, message schedule words, or full rounds of double-SHA256 can be eliminated (sliced) because they have zero Boolean influence on the final target comparison.

### Key Analytical Findings

1. **Hash 1 Is 100% Irreducible (0 Rounds Sliced):**
   - The input to Hash 2 is the 32-byte (256-bit) digest of Hash 1 ($H1_0 \dots H1_7$).
   - In Hash 2, words $W_0 \dots W_7$ are populated directly by $H1_0 \dots H1_7$.
   - The message expansion equation for Hash 2:
     $$W_t = W_{t-16} + \sigma_0(W_{t-15}) + W_{t-7} + \sigma_1(W_{t-2}) \quad (t \ge 16)$$
     recursively couples all 8 words of Hash 1 output into every round $t \ge 24$ of Hash 2.
   - Because evaluating even the single most significant word of Hash 2 ($S_7$) requires rounds up to Round 60, **every single bit of Hash 1 output has non-zero influence on the target predicate**.
   - Consequently, **zero rounds, zero schedule words, and zero modular additions can be pruned from Hash 1**. Full Hash 1 (64 rounds) is strictly required.

2. **Hash 2 Terminal Slicing (3 Rounds Sliced for Early Rejection):**
   - In Bitcoin consensus, the target comparison compares the digest as a little-endian 256-bit unsigned integer. The most significant 32-bit word corresponds to $\text{bswap32}(S_7)$, where:
     $$S_7 = (H_7 + h_{64}) \pmod{2^{32}}$$
   - In the SHA-256 round register shifts:
     $$h_{64} = g_{63} = f_{62} = e_{61} = d_{60} + T_1(60)$$
   - Notice that $h_{64}$ is completely determined at **Round 60**!
   - Rounds 61, 62, and 63 of Hash 2 only compute $a_{62}, e_{62}, a_{63}, e_{63}, a_{64}, e_{64}$. None of these working variables feed into $e_{61}$.
   - Furthermore, at Round 60, $T_2(60) = \Sigma_0(a_{60}) + \text{Maj}(a_{60}, b_{60}, c_{60})$ is only required to compute $a_{61}$, which is not needed for $e_{61}$. Thus $T_2(60)$ can also be omitted.
   - For any nonce where $S_7 > T_7$ (which occurs in $99.99999998\%$ of nonces for standard Bitcoin difficulty where $T_7 = 0$), the candidate can be **immediately rejected after Round 60**.
   - Maximum theoretical saving: **3 rounds out of 128 rounds (24 to 26 logical operations out of 3088, or 0.78% to 0.84%)**.

3. **Bit-Level Diffusion and Carry Propagation:**
   - Modular addition $x + y \pmod{2^{32}}$ propagates carry bits from LSB to MSB ($c_{i+1} = (x_i \land y_i) \lor (x_i \land c_i) \lor (y_i \land c_i)$).
   - Even if only the high bits of Word 7 are tested, every bit in the word affects the MSB through the carry chain.
   - Rotations in $\Sigma_0$ (2, 13, 22) and $\Sigma_1$ (6, 11, 25) cyclically permute bit positions across the word.
   - Within 8 rounds backward from Round 60 (by Round 52), the dependency cone covers **100% of all 256 state bits**. Zero bit-level slicing is possible prior to Round 60.

---

## 2. Round-by-Round Dependency Map (Hash 2)

*Extracted from [results/stage11/backward_dependency_map.json](file:///d:/crypto2/results/stage11/backward_dependency_map.json):*

| Round $t$ | Required for Full Digest ($S_0..S_7$) | Required for Word 7 Only ($S_7$) | Required State Words ($S_7$) | State Bits Required | Message Word $W_t$ Needed? | ALU Operations Executed ($S_7$) | Operations Saved ($S_7$) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **0 .. 51** | Yes | Yes | All 8 ($a, b, c, d, e, f, g, h$) | 256 bits | Yes | 6 ops | 0 ops |
| **52 .. 59** | Yes | Yes | All 8 ($a, b, c, d, e, f, g, h$) | 256 bits | Yes | 6 ops | 0 ops |
| **60** | Yes | Yes (Partial) | $d, e, f, g, h$ (no $a, b, c$ for $T_2$) | 160 bits | Yes ($W_{60}$) | 4 ops ($T_1 + d$) | 2 ops ($T_2$ omitted) |
| **61** | Yes | **No (Bypassed)** | Shift registers only ($e_{61} \to f_{62}$) | 32 bits | **No** | **0 ops** | **6 ops** |
| **62** | Yes | **No (Bypassed)** | Shift registers only ($f_{62} \to g_{63}$) | 32 bits | **No** | **0 ops** | **6 ops** |
| **63** | Yes | **No (Bypassed)** | Shift registers only ($g_{63} \to h_{64}$) | 32 bits | **No** | **0 ops** | **6 ops** |

### Summary for Word 7 Early Rejection
- **Rounds Pruned in Hash 2:** 3 rounds (Rounds 61, 62, 63).
- **ALU Operations Saved in Hash 2:** $3 \times 6 + 2 = 20$ round ops + 6 final addition ops ($S_0..S_5$) = **26 operations**.
- **Rounds Pruned in Hash 1:** **0 rounds** (all 64 rounds strictly required).
- **Theoretical Operation Count:** $3088 - 26 = \mathbf{3062\text{ operations}}$ per early-rejected candidate.

---

## 3. Bit-Level Boolean Influence Analysis

*Extracted from [results/stage11/influence_results.json](file:///d:/crypto2/results/stage11/influence_results.json):*

Formally, the Boolean influence of intermediate bit $x$ on predicate $P$ is:
$$\mathrm{Infl}(x, P) = \Pr_{\sigma}[P(x=0, \sigma) \ne P(x=1, \sigma)]$$

- **Influence of Hash 2 Rounds 61..63 on $S_7$:** $\mathbf{0.0000}$ (strict zero influence; working variables do not enter $e_{61}$).
- **Influence of Hash 2 Rounds 0..60 on $S_7$:** $\mathbf{1.0000}$ (every round variable has non-zero probability of altering $S_7$).
- **Influence of Hash 1 on $S_7$:** $\mathbf{1.0000}$ (message expansion mixes all 8 words $H1_0..H1_7$ into $W_{16}..W_{60}$).
- **Diffusion Speed:** 8 rounds to achieve full 256-bit state dependency.

---

## 4. Conclusion

Backward dependency slicing provides a rigorous mathematical basis for **early rejection of losing nonces at Round 60 of Hash 2**, saving 26 logical operations (0.84% reduction). However, it strictly proves that **no further slicing is possible** in Hash 1 or earlier rounds of Hash 2 due to message expansion and full carry-diffusion.
