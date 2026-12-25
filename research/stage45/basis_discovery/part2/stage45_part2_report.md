# Stage 45 Part 2 — Basis Transformation + Carry Divergence

## Scope
This experiment tests whether the Stage 45 Part 1 GF(2)^64 basis remains reusable through the remaining SHA-256 rounds. Part 1 does not serialize basis vectors or coefficients, so Part 2 deterministically replays Part 1 residual extraction, checks each N's rank/correction summary against the saved JSON, serializes the rebuilt basis in `stage45_part1_basis_replay.json`, and reloads it before probing.

## Method
For each round 4–63, transform the shared base state and each current basis delta using the base candidate's message word. Reconstruct predicted candidate outputs from Part 1 coefficients, compare to the recorded exact trace, and form explicit candidate-specific correction deltas. Record the exact modular-addition input pairs and carry masks at all seven round additions. Candidate trace generation, basis transforms, corrections, reconstruction, and canonical oracle work are all charged.

## Results
| N | Part 1 rank | Unique corrections | First prediction failure round | Prediction mismatches across rounds | Exact corrected reconstruction | Total work | Work/candidate | CCF |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 8 | 16 | 4 | 858 | True | 445,220 | 27826.25 | 0.252711 |
| 64 | 12 | 64 | 4 | 3,724 | True | 1,780,541 | 27820.95 | 0.252759 |
| 256 | 14 | 256 | 4 | 15,202 | True | 7,171,498 | 28013.66 | 0.251020 |
| 1,024 | 17 | 1,024 | 4 | 61,254 | True | 29,083,884 | 28402.23 | 0.247586 |
| 4,096 | 22 | 4,096 | 4 | 245,560 | True | 119,550,496 | 29187.13 | 0.240928 |
| 16,384 | 26 | 16,384 | 4 | 982,840 | True | 498,444,290 | 30422.63 | 0.231144 |

## Carry and Sharing Sample: N=16,384
| Round | Distinct schedule words | Distinct actual states | Basis prediction mismatches | Distinct carry masks by 7 addition sites | Max carry-run by site |
|---:|---:|---:|---:|---|---|
| 4 | 1 | 16384 | 16373/16384 | 3971, 9709, 13618, 1, 4496, 16161, 5106 | 24, 27, 28, 0, 19, 29, 30 |
| 16 | 1 | 16384 | 16373/16384 | 16314, 16321, 14240, 14656, 16327, 16325, 16330 | 31, 31, 25, 28, 29, 31, 31 |
| 36 | 16383 | 16384 | 16383/16384 | 16321, 16329, 14554, 16322, 16328, 16324, 16324 | 30, 31, 26, 30, 31, 30, 31 |
| 63 | 16384 | 16384 | 16383/16384 | 16320, 16325, 13014, 16305, 16322, 16328, 16324 | 31, 30, 30, 29, 31, 30, 31 |

Every round record is in `stage45_part2_results.json`, including input/output XOR Hamming weights, state multiplicity, shared Sigma/Ch/Maj/T1/T2 counts, addition input diversity, carry-pattern count and chain span.

## Exactness
Candidates checked: 21,840; per-round corrected-state reconstruction mismatches: 0; final-state reconstruction mismatches: 0; final SHA-256d mismatches: 0; FP: 0; FN: 0. All are required to be zero. Oracle: `stage13.src.baseline.baseline_sha256d.sha256d_reference`.

## Operation Accounting
Aggregate categories: `{'C_basis_transform': 249480, 'C_shared_rounds': 9360, 'C_candidate_correction': 225686704, 'C_carry_handling': 110780065, 'C_reconstruction': 154967520, 'C_verification': 11203920, 'C_oracle': 153578880, 'C_total': 656475929}`. Aggregate C_total=656,475,929; C_per_candidate=30058.42; same-model canonical baseline=153,578,880; CCF=0.233944. Full per-N ledger definitions are in `stage45_part2_operation_ledger.json`.

## Scaling
Fit `C_total(N) = a*N^alpha, fit in log-log space` by ordinary least squares of ln(C_total) against ln(N); residuals and R2 also reported in original work units. $\alpha=1.012441$, original-work RMSE=3.797e+06, $R^2=0.999549$. Classification: **linear** over these six finite N values. No sublinear result is assumed.

## Interpretation
Representation compression is the Part 1 storage description. Reusable computation is tested by exact basis-prediction match rates and shared intermediate counts. Actual computational compression requires lower total work after candidate corrections, carry handling, reconstruction, and oracle verification. Here exact candidate corrections are explicitly retained; a smaller basis or shared intermediate count alone is not a compression claim.
