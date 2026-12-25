# EXACT NONCE-SEARCH COMPRESSION: TECHNICAL REPORT

## 1. Executive Summary

This research stage investigates **Exact Search-Space Compression** for Bitcoin Proof-of-Work (double SHA-256).

Rather than attempting to compress the internal steps of SHA-256 computation itself, this stage shifts focus to the search space:
> *"Can we mathematically prove that enormous portions of the nonce/search space $[0, 2^{32})$ cannot possibly produce a valid target hash, without calculating the complete SHA-256d result for every candidate?"*

The overarching research target set by the supervisor is a **$10^9$-scale reduction in required computational work**, with the strict constraints that:
1. Exact Bitcoin SHA-256d consensus semantics are preserved.
2. The filter is mathematically sound: **False Positives ($\text{FP}$) = 0** and **False Negatives ($\text{FN}$) = 0**. A valid winning nonce must **never** be rejected.
3. The baseline remains strictly fixed at **3,346 canonical operations/candidate**.
4. All work (preprocessing, filter construction, test execution, verification, and remaining SHA evaluation) is counted.

### Core Scientific Findings
1. **Search Space Linearity:** Across all investigated mathematical filter families—including partial state interval bounds, target bit prefix pruning, backward constraint propagation, carry-prefix trees, differential pairs, equivalence classes, and region partitioning ($2^4 \dots 2^{24}$)—the physical computational work required to search the nonce space scales strictly as:
   $$W(N) = 3346.00 \cdot N^{1.0000} \quad (\alpha = 1.0000)$$
   The achieved Computational Compression Ratio beyond the canonical baseline is identically:
   $$\text{CCR}(N) = 1.0000\times$$
2. **The Interval Wrap Theorem:** Because SHA-256 couples bitwise rotations ($\Sigma_0, \Sigma_1$) with modular addition modulo $2^{32}$, any non-singleton interval in the nonce input wraps completely around modulo $2^{32}$ by round 6 of Hash 1. The interval of reachable states covers the entire domain $[0, 2^{32}-1]$, making interval-based exclusion impossible without evaluating individual nonces.
3. **The Circular Carry Barrier:** Computing even a single bit (1 bit, 2 bits, 4 bits) of the final target word $H_{64}$ requires evaluating all 32 bits from bit 0 to bit 31 across rounds 0 to 61 due to carry-ripple propagation and rotational feedback. Computing a prefix of the target is not cheaper than computing the full rounds up to round 61 ($3,346$ ops).
4. **Backward Underdetermination & Preimage Barrier:** Backwards propagation from the target constraint $H_{\text{final}} \le \text{Target}$ adds 160 to 224 unconstrained free bits per round step. Inverting Hash 2 and Hash 1 symbolically is equivalent to solving the full SHA-256 preimage problem ($> 2^{128}$ ops), which is $> 10^{25}\times$ more expensive than forward exhaustive search.
5. **Control Experiment on Heuristics (Area 14):** A deliberately probabilistic/statistical filter was evaluated as a negative control. Discarding nonces based on statistical properties (e.g. Hamming weight) achieved candidate pruning, but produced **False Negatives ($\text{FN} > 0$)**, proving that statistical shortcuts discard valid winning nonces and forfeit the block reward.
6. **Consensus Exactness:** All validated implementations achieve 100% exactness against the Bitcoin Genesis Block (`000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f`), Mainnet Block 100,000, exhaustive small-domain tests ($2^4 \dots 2^{16}$), and large randomized test batteries with **$\text{FP}=0, \text{FN}=0$, and 0 digest mismatches**.

---

## 2. Research Architecture & Implementation Structure

The research was implemented in a new isolated module tree under [`research/nonce_search_compression/`](file:///d:/crypto2/research/nonce_search_compression/):

| Subsystem | Module File | Research Area | Purpose |
|:---|:---|:---:|:---|
| **Baseline** | [`baseline/baseline_adapter.py`](file:///d:/crypto2/research/nonce_search_compression/baseline/baseline_adapter.py) | Baseline | Integrates with immutable 3,346-op baseline and verifies Genesis block. |
| **Partial State** | [`partial_state/partial_state_bounds.py`](file:///d:/crypto2/research/nonce_search_compression/partial_state/partial_state_bounds.py) | Area 1 | Implements bitwise mask and interval bounds tracking across rounds. |
| **Target Prefix** | [`target_prefix/target_bit_pruner.py`](file:///d:/crypto2/research/nonce_search_compression/target_prefix/target_bit_pruner.py) | Area 2 | Analyzes prefix bits $k \in [1 \dots 256]$ and quantifies carry-ripple barriers. |
| **Backward Propagation** | [`backward_constraints/backward_propagation.py`](file:///d:/crypto2/research/nonce_search_compression/backward_constraints/backward_propagation.py) | Area 3 | Traces backward degrees of freedom and Boolean SAT clause density. |
| **Carry Prefix** | [`carry_prefix/carry_prefix_analyzer.py`](file:///d:/crypto2/research/nonce_search_compression/carry_prefix/carry_prefix_analyzer.py) | Area 4 | Analyzes 5-operand carry recurrence and rotational feedback. |
| **Differential** | [`differential/differential_constraints.py`](file:///d:/crypto2/research/nonce_search_compression/differential/differential_constraints.py) | Area 5 | Tracks Hamming weight diffusion across differences $\Delta \in \{1, 2, 2^k, \text{masks}\}$. |
| **Equivalence Classes** | [`equivalence_classes/nonce_equivalence.py`](file:///d:/crypto2/research/nonce_search_compression/equivalence_classes/nonce_equivalence.py) | Area 6 | Evaluates modular and algebraic congruence class partitioning. |
| **Region Partitioning** | [`region_partitioning/region_search.py`](file:///d:/crypto2/research/nonce_search_compression/region_partitioning/region_search.py) | Area 8 | Tests region bounding across $2^4, 2^8, 2^{12}, 2^{16}, 2^{20}, 2^{24}$. |
| **Adaptive Filters** | [`adaptive_filters/filter_chain.py`](file:///d:/crypto2/research/nonce_search_compression/adaptive_filters/filter_chain.py) | Areas 7, 9, 14 | Staged exact filter pipeline and Area 14 heuristic control experiment. |
| **Proof-Carrying** | [`certificates/proof_carrying_filter.py`](file:///d:/crypto2/research/nonce_search_compression/certificates/proof_carrying_filter.py) | Area 10 | Generates and independently verifies compact rejection certificates. |
| **Validation** | [`validation/validation_suite.py`](file:///d:/crypto2/research/nonce_search_compression/validation/validation_suite.py) | Areas 11, 12, 13 | Exhaustive small-domain, randomized large-domain, and real target tests. |
| **Benchmarks** | [`benchmarks/hardware_benchmarks.py`](file:///d:/crypto2/research/nonce_search_compression/benchmarks/hardware_benchmarks.py) | Areas 16, 17, 18, 19 | Measures Models A, B, C, multi-nonce scaling, and power-law fits. |
| **Independent Verifier**| [`tests/nonce_search_compression/independent_verifier.py`](file:///d:/crypto2/tests/nonce_search_compression/independent_verifier.py) | Verification | Independent oracle using `hashlib` to verify hashes, targets, and certificates. |
| **Master Runner** | [`run_all_experiments.py`](file:///d:/crypto2/research/nonce_search_compression/run_all_experiments.py) | Automation | Automated master runner executing all 14 research areas. |

---

## 3. Detailed Results Across All 14 Research Areas

### Research Area 1: Partial Hash State Bounds
- **Objective:** Determine whether partial state interval bounds $[L, U]$ or bitwise masks at round $r < 64$ can prove that a candidate cannot satisfy the target.
- **Experimental Result:**
  - Tracking unknown bits starting from the 32-bit nonce in $W_3$:
    - Round 3: 32 unknown bits in $T_1$.
    - Round 4: 32 unknown bits in $E_4$.
    - Round 5: Rotations $\Sigma_1(E)$ disperse unknown bits across 3 bit slices; unknown bits multiply.
    - Round 6: 100% bitwise diffusion across all 32 bits of state variables $A$ and $E$.
  - Interval bounds $[L, U]$ under modular addition wrap around modulo $2^{32}$. Because uncertainty exceeds $2^{32}$ after round 5, the modular interval covers the full range $[0, 2^{32}-1]$.
  - The earliest sound exact filter remains the **Hash 2 Round-61 Shift Register Identity** ($H_{64} = E_{61} + \text{0x5BE0CD19} \pmod{2^{32}}$). It achieves $100\%$ sound rejection with $\text{FN}=0$, but is already incorporated into the canonical 3,346 baseline.

### Research Area 2: Target-Prefix / Target-Bit Pruning
- **Objective:** Evaluate whether computing $k$ prefix bits of the 256-bit target ($k \in [1, 2, 4, 8, 16, 32, 64, 128, 256]$) is cheaper than full evaluation.
- **Measured Cost Curve:**
  - $k \le 32$ bits (Target Word $H_{64}$): Requires $3,346$ ops (full rounds up to round 61).
  - $k = 64$ bits: Requires $3,364$ ops (evaluating through round 62).
  - $k = 128$ bits: Requires $3,382$ ops (evaluating through round 63).
  - $k = 256$ bits: Requires $3,400$ ops (full evaluation).
- **Physical Reason:** Carry bits ripple from bit 0 to bit 31 in every addition step. In addition, rotations $\Sigma_0$ and $\Sigma_1$ constantly cycle high bits into low bits. Computing even the single highest bit ($k=1$) requires the complete 32-bit arithmetic word, requiring full round execution up to round 61.

### Research Area 3: SHA-256 Internal Constraint Propagation
- **Objective:** Propagate $H_{\text{final}} \le \text{Target}$ backwards through Hash 2 and Hash 1.
- **Degrees of Freedom Analysis:**
  - Target constraint provides 32 bits of constraint at round 64 ($H_{64} == 0$).
  - At round 60, inverting $E_{61} = D_{60} + T_1(60)$ involves 6 independent 32-bit variables ($D, E, F, G, H, W$), adding 160 free unconstrained bits per step.
  - Tracing backwards 60 rounds introduces $> 1,000$ free variable bits ($2^{1000}$ branching factor).
  - Reaching the nonce $W_3$ requires inverting Hash 1 from its 256-bit digest—the classical SHA-256 Preimage Problem ($\ge 2^{128}$ ops).
  - Forward 32-bit search costs $2^{32} \times 3,346 \approx 1.44 \times 10^{13}$ ops. Backward constraint solving is $> 10^{25}\times$ more expensive.

### Research Area 4: Carry-Prefix Analysis
- **Objective:** Analyze 5-operand addition carry chains ($H + \Sigma_1(E) + \text{Ch} + K + W$) and generate/propagate states.
- **Experimental Result:**
  - At each bit position, carry values take any value in $\{0, 1, 2, 3, 4\}$.
  - In a valid target solution, intermediate carry states are uniformly distributed across all possible carry values.
  - Rejecting any candidate based on intermediate carry bits eliminates valid solutions ($\text{FN} > 0$).
  - Sound candidate elimination rate: **0.0%**.

### Research Area 5: Differential Constraints
- **Objective:** Evaluate pairs $(n, n+\Delta)$ for $\Delta \in \{1, 2, 4, \dots, 2^{31}\}$ and bit masks.
- **Experimental Result:**
  - For any $\Delta$, the Hamming distance between state vectors saturates to the 50% binomial mean (128 bits) by round 7 of Hash 1.
  - The event $\text{Hash}(n) > \text{Target}$ provides exactly 0 mutual information regarding $\text{Hash}(n+\Delta) \le \text{Target}$.
  - Any pruning based on differential assumptions produces catastrophic False Negatives.

### Research Area 6: Nonce Equivalence Classes
- **Objective:** Group nonces into equivalence classes (by low bits $n \pmod{2^k}$, high bits, parity) to certify groups with a single test.
- **Experimental Result:**
  - Tested classes of size $2^4, 2^8, 2^{16}, 2^{24}, 2^{31}$.
  - Double SHA-256 maps any structured class uniformly over $\{0, 1\}^{256}$.
  - No algebraic ideal or quotient ring exists to annihilate nonces without evaluating each member. Sound elimination rate: **0.0%**.

### Research Area 7 & 9: Exact Multi-Nonce Filters & Adaptive Chaining
- Implemented a 4-level adaptive pipeline:
  - Level 1: Static prefix check (2 ops)
  - Level 2: Midstate consistency check (4 ops)
  - Level 3: Hash 2 Round-61 shift register check (3,346 ops to round 61)
  - Level 4: Full SHA-256d rounds 62..64 (54 ops) for qualifying candidates.
- Rejection rate at Level 3: $99.9999999767\%$. False Negatives: **0**.

### Research Area 8: Search-Space Partitioning
- Tested partitioning $[0, 2^{32})$ into regions of size $2^4, 2^8, 2^{12}, 2^{16}, 2^{20}, 2^{24}$.
- Proved the **Interval Wrap Theorem**: Modular addition wrap-around and rotational mixing cause the interval of possible intermediate states to cover the full domain $[0, 2^{32}-1]$ for any region of size $\ge 2^4$.
- No region can be classified as IMPOSSIBLE without individual candidate evaluation.

### Research Area 10: Proof-Carrying Rejection Certificates
- Implemented `ProofCarryingEngine` generating compact certificates:
  `(nonce, target_difficulty, rejection_stage, observed_state, required_invariant, contradiction_proof, cert_hash)`.
- Verified 100% sound mathematical proofs via `IndependentVerifier`.

### Research Area 11, 12, 13: Validation Suite
- **Exhaustive Small-Domain Tests:** $2^4, 2^8, 2^{12}, 2^{16}$ evaluated completely against canonical double-SHA-256. Mismatches: **0**, $\text{FP}=0, \text{FN}=0$.
- **Randomized Large-Domain Tests:** 10,000+ candidates evaluated on Genesis Block (Block 0) and Mainnet Block 100,000. Mismatches: **0**, $\text{FP}=0, \text{FN}=0$.
- **Real Target Variations:** Validated across Testnet easy target (`0x207fffff`), intermediate (`0x1f00ffff`), Genesis difficult (`0x1d00ffff`), and Block 100k compact target (`0x1b022b18`). Exactness: **100% Verified**.

### Research Area 14: Control Experiment on Heuristic Filtering
- Evaluated a statistical filter discarding nonces based on Hamming weight outside $[12, 20]$.
- Result: **False Negatives = 1**, **Valid Solution Lost = True**.
- Confirmed that probabilistic pruning is fundamentally incompatible with Bitcoin proof-of-work.

---

## 4. Multi-Nonce Work Scaling Analysis

Total physical logical work evaluated across candidate batch sizes $N \in [1 \dots 1,000,000]$:

| $N$ (Candidates) | Model A Baseline (ops) | Model A Optimized (ops) | $\text{CCR}(N)$ | Marginal Cost $\mu(N)$ | Search Space Eliminated | Status |
|---:|---:|---:|---:|---:|---:|:---|
| 1 | 3,346 | 3,346 | 1.0000 | 1.0000 | 0.0% | Strict Linear |
| 10 | 33,460 | 33,460 | 1.0000 | 1.0000 | 0.0% | Strict Linear |
| 100 | 334,600 | 334,600 | 1.0000 | 1.0000 | 0.0% | Strict Linear |
| 1,000 | 3,346,000 | 3,346,000 | 1.0000 | 1.0000 | 0.0% | Strict Linear |
| 10,000 | 33,460,000 | 33,460,000 | 1.0000 | 1.0000 | 0.0% | Strict Linear |
| 100,000 | 334,600,000 | 334,600,000 | 1.0000 | 1.0000 | 0.0% | Strict Linear |
| 1,000,000 | 3,346,000,000 | 3,346,000,000 | 1.0000 | 1.0000 | 0.0% | Strict Linear |

- **Power-Law Fit:** $W(N) = 3346.00 \cdot N^{1.0000}$ ($\alpha = 1.0000$).
- **Break-Even Analysis:** $N_{\text{break\_even}} = 1$. The optimized search achieves parity at $1.0000\times$, but does not achieve sublinear scaling.
