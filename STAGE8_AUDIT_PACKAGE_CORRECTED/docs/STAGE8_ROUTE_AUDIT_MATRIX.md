# STAGE 8 — ROUTE AUDIT MATRIX

This matrix records the exact empirical evaluation, exactness status, measured gain, and formal disposition for all 8 routes investigated in Stage 8.

---

## Route Disposition Table

| Route | Name | Status | Claimed Gain | Exactness | Main Evidence | Reason Retained / Killed |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| **A** | **Prefix Certification** | **RETAINED** | 4.69% rounds saved in Hash 2 (+3.04% C scanner) | 100% PASS (FP=0, FN=0) | [stage8_prefix_results.json](file:///d:/crypto2/experiments/stage8_prefix_results.json), [prefix_certifier.py](file:///d:/crypto2/stage8/route_a_prefix/prefix_certifier.py) | **RETAINED**: Exact shift-register identity $H_7 == 0 \iff e_{61} == 0xA41F32E7$ enables zero-error early termination at round 61 for 99.99999998% of candidates. |
| **B** | **Interval Propagation** | **KILLED** | 1.0x (0% gain) | 100% PASS (Bounds sound but trivial) | [stage8_interval_results.json](file:///d:/crypto2/experiments/stage8_interval_results.json), [interval_propagation.py](file:///d:/crypto2/stage8/route_b_interval/interval_propagation.py) | **KILLED**: Modular addition wrap-around and cross-lane rotations cause interval precision to drop to 0% known bits by round 6. Cannot certify target early. |
| **C** | **Bit-Target Dependency** | **KILLED** | 1.0x (0% gain) | 100% PASS | [stage8_bit_target_results.json](file:///d:/crypto2/experiments/stage8_bit_target_results.json), [bit_dependency.py](file:///d:/crypto2/stage8/route_c_bit_target/bit_dependency.py) | **KILLED**: Backward dependency cone of MSB bit 31 saturates to 100% of all 256 state bits by round 57. Cannot prune state words before round 58. |
| **D** | **Backward Constraints** | **KILLED** | 1.0x (0% gain) | 100% PASS (Inversion exact but intractable) | [stage8_backward_results.json](file:///d:/crypto2/experiments/stage8_backward_results.json), [backward_constraints.py](file:///d:/crypto2/stage8/route_d_backward/backward_constraints.py) | **KILLED**: Underdetermined ARX additions and nonlinear multiplexers cause predecessor states to explode by $2^{32}$ per backward round. Intractable beyond round 60. |
| **E** | **MITM Decomposition** | **KILLED** | < 1.0x ($2^{-96}\times$ vs scan) | 100% PASS (Reduced-width only) | [stage8_mitm_results.json](file:///d:/crypto2/experiments/stage8_mitm_results.json), [mitm_decomposition.py](file:///d:/crypto2/stage8/route_e_mitm/mitm_decomposition.py) | **KILLED**: Full 256-bit SHA-256 MITM requires $O(2^{128})$ operations and $\sim 10^{28}$ Petabytes memory, which is $2^{96}\times$ slower than direct $2^{32}$ forward scan. |
| **F** | **Second Hash Specialization** | **RETAINED** | 1.0814x (in Hash 2) / 144 ops saved | 100% PASS (FP=0, FN=0) | [stage8_second_hash_results.json](file:///d:/crypto2/experiments/stage8_second_hash_results.json), [second_hash_specialization.py](file:///d:/crypto2/stage8/route_f_second_hash/second_hash_specialization.py) | **RETAINED**: Fixed 32-byte input geometry ($W_8=0x80000000, W_{9..14}=0, W_{15}=0x100$) eliminates 61 schedule ops, 8 compression adds, and 75 ops in early exit. |
| **G** | **Target Specialization** | **RETAINED** | Formal classification & boundary speedups | 100% PASS | [stage8_target_specialization_results.json](file:///d:/crypto2/experiments/stage8_target_specialization_results.json), [target_specialization.py](file:///d:/crypto2/stage8/route_g_target/target_specialization.py) | **RETAINED**: Formally categorizes general vs Bitcoin-specific vs target-specific exact rules. Proves $O(1)$ short-circuit on $T=0$ and exactness for $T < 2^{224}$. |
| **H** | **Partial Evaluation Search** | **RETAINED** | 1.0893x vs midstate / 1.4531x vs naive | 100% PASS (FP=0, FN=0) | [stage8_partial_eval_results.json](file:///d:/crypto2/experiments/stage8_partial_eval_results.json), [partial_eval_search.py](file:///d:/crypto2/stage8/route_h_partial/partial_eval_search.py) | **RETAINED**: Automated rewrite search retains 6 sound rules (midstate, schedule zero-pruning, zero-bypass, constant folding, round 61 exit, DRDP tree) and rejects unsound speculative cuts. |

---

## Quantitative Summary

- **Routes Tested**: 8
- **Routes Retained**: 4 (Routes A, F, G, H)
- **Routes Killed**: 4 (Routes B, C, D, E)
- **Best Validated Fundamental Algorithmic Gain**: **1.0893x** vs midstate baseline (**1.4531x** vs unoptimized naive reference).
- **Target 10³×**: **NOT ACHIEVED** (Remaining gap: 917.97x).
