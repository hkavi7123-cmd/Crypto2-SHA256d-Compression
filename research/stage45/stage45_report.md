# Stage 45 — Residual Basis Representation

## A. Objective
Determine whether exact SHA-256d residual states admit a reusable basis that reduces the candidate-specific work needed to transform and reconstruct those states. Storage reduction alone is not considered computational compression.

## B. Mathematical Representation
For candidate $i$, let $R_i$ be the 256-bit SHA-256 state entering round 4 of first-pass chunk 2. Choose $B=R_0$ and define $E_i=R_i\oplus B$. Then $R_i=B\oplus E_i$ exactly over GF(2). This choice describes the data; it does not imply SHA operations are GF(2)-linear.

## C. Basis-Construction Method
For each N, the experiment evaluates an incremental exact GF(2) XOR basis, an independent GF(2) rank pass, eight per-word GF(2) bases, a sparse bit-position basis with indexed corrections, and an adjacent-difference basis. Every encoded residual is reconstructed and compared bit-for-bit. Basis construction and encoding costs are counted.

## D. Basis-Rank Results
| N | Residual dimension | XOR basis rank | Basis size (bits) | Average correction terms | Maximum correction terms | XOR representation size (bits) | Total measured work | Runtime (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 256 | 8 | 2,048 | 2.56 | 5 | 2,432 | 667,299 | 0.14 |
| 64 | 256 | 12 | 3,072 | 4.25 | 8 | 4,352 | 2,720,691 | 0.57 |
| 256 | 256 | 14 | 3,584 | 5.38 | 12 | 7,936 | 11,383,309 | 2.29 |
| 1,024 | 256 | 17 | 4,352 | 6.38 | 14 | 29,184 | 46,846,194 | 8.70 |
| 4,096 | 256 | 22 | 5,632 | 8.06 | 17 | 104,192 | 190,525,861 | 34.88 |
| 16,384 | 256 | 26 | 6,656 | 10.66 | 22 | 531,200 | 770,123,127 | 143.30 |

The largest-case word-level rank sum is 30; sparse support rank is 31; adjacent-difference rank is 26.

## E. Correction-Size Results
The XOR basis correction distribution for N=16,384 is `{'0': 1, '1': 10, '2': 41, '3': 110, '4': 236, '5': 449, '6': 751, '7': 1112, '8': 1481, '9': 1762, '10': 1926, '11': 1983, '12': 1868, '13': 1532, '14': 1162, '15': 886, '16': 573, '17': 288, '18': 130, '19': 53, '20': 21, '21': 7, '22': 2}`. Sparse correction sizes average 16.59 bits and peak at 26 bits. These are representation/storage measurements only.

## F. SHA-256 Transformation Analysis
The finite-family test compares $T(B\oplus E_i)$ with $T(B)\oplus\sum_j c_{ij}(T(B\oplus b_j)\oplus T(B))$. It tests XOR, rotation, shift, Ch, Maj, modular T1 addition, selected message-schedule words, and selected complete rounds. Each row reports exact output matches for all N candidates at the largest benchmark size.
| Operation | Input basis rank | Exact matches | Mismatches | Basis transform exact |
|---|---:|---:|---:|---|
| XOR(A,E) at round-4 input | 26 | 16384/16384 | 0 | True |
| ROTR(E,7) at round-4 input | 15 | 16384/16384 | 0 | True |
| SHR(E,3) at round-4 input | 15 | 16384/16384 | 0 | True |
| Ch at round 4 | 15 | 16384/16384 | 0 | True |
| Maj at round 4 | 15 | 16384/16384 | 0 | True |
| T1 modular sum at round 4 | 26 | 21/16384 | 16363 | False |
| full SHA-256 round at round 4 | 26 | 11/16384 | 16373 | False |
| Ch at round 5 | 43 | 120/16384 | 16264 | False |
| Maj at round 5 | 46 | 80/16384 | 16304 | False |
| T1 modular sum at round 5 | 85 | 9/16384 | 16375 | False |
| full SHA-256 round at round 5 | 85 | 9/16384 | 16375 | False |
| Ch at round 6 | 72 | 9/16384 | 16375 | False |
| Maj at round 6 | 78 | 8/16384 | 16376 | False |
| T1 modular sum at round 6 | 145 | 9/16384 | 16375 | False |
| full SHA-256 round at round 6 | 145 | 9/16384 | 16375 | False |
| Ch at round 8 | 96 | 4/16384 | 16380 | False |
| Maj at round 8 | 96 | 3/16384 | 16381 | False |
| T1 modular sum at round 8 | 252 | 3/16384 | 16381 | False |
| full SHA-256 round at round 8 | 252 | 3/16384 | 16381 | False |
| message schedule W[16] | 0 | 16384/16384 | 0 | True |
| message schedule W[18] | 14 | 1944/16384 | 14440 | False |
| message schedule W[19] | 14 | 5184/16384 | 11200 | False |
| message schedule W[20] | 31 | 16384/16384 | 0 | True |
| message schedule W[24] | 32 | 6/16384 | 16378 | False |
| message schedule W[32] | 64 | 4/16384 | 16380 | False |
| message schedule W[63] | 128 | 4/16384 | 16380 | False |

An exact fit on this finite family is empirical, not a proof for unseen states. Shared-basis evaluations and candidate direct evaluations are both costed.

## G. Carry Analysis
For every candidate and all 64 first-pass chunk-2 rounds, the experiment records distinct carry masks at seven modular-addition sites and maximum generate-to-stop carry-chain spans. The chain-span definition follows a generated carry through consecutive propagate bits until a non-propagate bit or word end.
- Round 3: distinct masks by addition site [1, 1, 1, 100, 1, 175, 241], max chain spans [5, 5, 4, 13, 4, 9, 11].
- Round 4: distinct masks by addition site [3971, 9709, 13618, 1, 4496, 16161, 5106], max chain spans [19, 15, 18, 1, 16, 18, 15].
- Round 8: distinct masks by addition site [16322, 16321, 9524, 1, 16313, 16321, 16336], max chain spans [16, 16, 18, 0, 15, 16, 18].
- Round 16: distinct masks by addition site [16314, 16321, 14240, 14656, 16327, 16325, 16330], max chain spans [17, 15, 17, 16, 16, 17, 16].
- Round 32: distinct masks by addition site [16325, 16330, 13471, 16328, 16331, 16320, 16310], max chain spans [16, 18, 14, 16, 20, 17, 15].
- Round 63: distinct masks by addition site [16320, 16325, 13014, 16305, 16322, 16328, 16324], max chain spans [18, 16, 18, 17, 19, 16, 17].

## H. Operation Accounting
Across all N runs, $C_{total}=1,022,266,481$ logical work units, $C_{per candidate}=46807.07$, and same-model canonical CCF=0.150234. Category totals: `{'C_basis_construction': 37944116, 'C_candidate_correction': 6399120, 'C_carry_analysis': 599085240, 'C_encoding': 50773172, 'C_reconstruction': 55855415, 'C_residual_generation': 117076464, 'C_shared_transform': 112634, 'C_verification': 155020320}`. The detailed per-N ledger and definitions are in `stage45_operation_ledger.json`. The historical Stage 13 count of 3,472 operations/hash uses a different accounting convention and is not mixed into this ratio.

## I. Exactness Validation
Candidates checked: 21,840; mismatches: 0; FP digest bits: 0; FN digest bits: 0. Oracle: `stage13.src.baseline.baseline_sha256d.sha256d_reference`. Basis state reconstruction is separately required to match every residual exactly.

## J. Scaling / α Analysis
Fit `C_total(N) = a + b*N^alpha` using grid search alpha; least-squares a,b; local covariance interval. $a=-194102$, $b=43801.6$, $\alpha=1.00730000$; approximate 95% covariance interval [1.00578223, 1.00881777]. RMSE=98002, $R^2=0.99999987$, residuals=`[146246.28966584237, 25079.378994621336, -99010.87745804898, -140448.89447958022, 77421.47977116704, -9287.376494526863]`. The fit is based on six deterministic sizes and the interval is model-fit uncertainty, not repeated-run uncertainty. Classification: **linear**.

## K. CCF
CCF is same-model direct canonical SHA-256d work divided by the full Stage 45 work, including residual generation, representation construction, encoding, transforms, correction, reconstruction, carry analysis, and verification. Aggregate CCF is 0.150234. No storage ratio is substituted for CCF.

## L. Falsification Assessment
Observed flags: `{'F1_basis_rank_grows_approximately_with_N': False, 'F2_candidate_corrections_are_approximately_independent': True, 'F3_basis_construction_is_candidate_proportional': True, 'F4_nonlinear_SHA_operations_break_basis_reuse': True, 'F5_carry_patterns_are_candidate_specific': True, 'F6_reconstruction_cost_scales_with_N': True, 'F7_alpha_approximately_1': False, 'F8_exactness_failure': False}`. Exact basis representation exists, but candidate corrections are distinct, candidate-proportional work remains, carry patterns vary, and nonlinear transforms fail the affine-basis prediction on the tested family where indicated by the probe table. Exactness failures: False.

## M. Breakthrough Assessment
Gate results: `{'substantial_exact_basis_reuse': True, 'candidate_correction_substantially_reduced': False, 'shared_SHA_transform_reusable': False, 'complete_operation_accounting': True, 'exact_reconstruction': True, 'fp_zero': True, 'fn_zero': True, 'zero_mismatches': True, 'reproducible_total_work_reduction': False, 'scaling_demonstrably_below_linear': False, 'overall_breakthrough': False}`. Overall breakthrough: **False**. No computational-compression claim is made. Basis rank/storage alone does not establish a cheaper exact SHA transformation.

## N. Recommendation for Stage 46
Do not pursue a basis as a standalone compression mechanism. If continuing, restrict work to a specific operation whose measured affine-preservation and candidate-correction costs are favorable, then verify that composition across multiple SHA rounds remains exact and below direct per-candidate work. No Stage 43 document was present in this checkout; Stage 44's report and implementation were inspected before this experiment.
