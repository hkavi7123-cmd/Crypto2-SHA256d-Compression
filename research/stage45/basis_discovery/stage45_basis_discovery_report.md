# Stage 45 — Residual Basis Discovery

## Scope
This is the first discovery experiment only. It tests the exact Stage 42 round-3 active residual $(A_3,E_3)$, constructs/reconstructs an XOR basis, and continues each reconstructed SHA-256d state to the independent oracle. It does **not** transform a basis through SHA-256 operations and makes no computational-compression claim.

## Residual and Basis
Each residual is 64 bits: the two active words $A_3$ and $E_3$ after the nonce enters round 3. Six other words are verified shared. The bit-vector basis is built over corrections $E_i=R_i\oplus R_0$ in GF(2)^64. Coefficients are exact basis coordinates; residual reconstruction is checked against every original pair.

Bitcoin nonce wire order is little-endian. The integer nonce is converted to SHA message word W3 by interpreting those four wire bytes as a big-endian SHA word. Stage 42's active-word equations are checked candidate-by-candidate using that conversion.

## Results
| N | Residual bits | Rank | Basis elements | Unique corrections | Mean coefficient terms | Max coefficient terms | Mean correction HW | Represented bits | Total work | Runtime (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 64 | 8 | 8 | 16 | 2.56 | 5 | 7.06 | 704 | 255,787 | 0.04 |
| 64 | 64 | 12 | 12 | 64 | 4.25 | 8 | 8.45 | 1,856 | 1,016,954 | 0.15 |
| 256 | 64 | 14 | 14 | 256 | 5.38 | 12 | 8.00 | 5,056 | 4,062,024 | 0.61 |
| 1,024 | 64 | 17 | 17 | 1,024 | 6.38 | 14 | 10.25 | 25,728 | 16,254,181 | 2.45 |
| 4,096 | 64 | 22 | 22 | 4,096 | 8.06 | 17 | 15.00 | 99,776 | 65,044,064 | 9.62 |
| 16,384 | 64 | 26 | 26 | 16,384 | 10.66 | 22 | 16.59 | 526,016 | 260,512,604 | 38.88 |

## Exactness
Aggregate candidate checks: 21,840; Stage 42 formula mismatches: 0; shared-state mismatches: 0; residual reconstruction mismatches: 0; full-state reconstruction mismatches: 0; digest mismatches: 0; FP: 0; FN: 0. Oracle: `stage13.src.baseline.baseline_sha256d.sha256d_reference`.

## Operation Accounting
Aggregate C_total=347,145,614; C_per_candidate=15894.95; same-model canonical baseline=153,578,880; CCF=0.442405. Category totals: `{'C_basis_construction': 431567, 'C_encoding': 2050176, 'C_coefficient_generation': 431666, 'C_residual_generation': 102604320, 'C_preprocessing': 14532, 'C_reconstruction': 85872313, 'C_verification': 2162160, 'C_oracle': 153578880, 'C_total': 347145614}`. See `stage45_basis_discovery_operation_ledger.json` for definitions. The oracle work is counted using the same three-compression model as the direct baseline.

## Interpretation
Ranks across N are: [8, 12, 14, 17, 22, 26]. Unique corrections across N are: [16, 64, 256, 1024, 4096, 16384]. Rank describes the chosen finite residual family, not a reusable SHA transformation. The representation cost includes base, basis vectors, and fixed-width coefficients; it is not interpreted as computation saved. Full digest continuation and independent oracle checks are included in reported work.

Observed log-log rank-growth slope: 0.162939. Observed rank grows sublinearly over these tested sizes, but the residual dimension is fixed at 64 bits, so the finite-range slope is not evidence of reduced candidate computation or an asymptotic complexity result.
