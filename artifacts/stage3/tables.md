### STAGE 3 SEVEN-WORKLOAD COMPILATION SUMMARY

| Test Workload | Description | N | C_ind | C_trans | CCR | mu(N) | Exactness | Status |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- | :--- |
| TestA_RepeatedComputation | test_a_repeated | 4 | 32 | 34 | 0.94x | 0.2500 | EXACT | OVERHEAD_DOMINATED |
| TestB_NegativeControl | test_b_negative_control | 4 | 8 | 16 | 0.50x | 1.0000 | EXACT | NO_COMPUTATIONAL_REDUCTION |
| TestC_CommutativeEquivalence | test_c_commutative | 2 | 2 | 19 | 0.11x | 1.0000 | EXACT | OVERHEAD_DOMINATED |
| TestD_DeltaRecurrence | test_d_delta_recurrence | 16 | 48 | 62 | 0.77x | 0.6250 | EXACT | OVERHEAD_DOMINATED |
| Test E (N-body / Multipole) | Scaling N=4096 | 4,096 | 2,883,584 | 154,262 | 18.69x | 0.0526 | NUMERICALLY_APPROXIMATE | ACCEPTED |
| Test F (FDTD / Wave Sweep) | Scaling N=4096 | 4,096 | 49,938,432 | 5,517,180 | 9.05x | 0.1102 | NUMERICALLY_APPROXIMATE | ACCEPTED |
| Test G (SHA-256d Control) | Scaling N=4096 | 4,096 | 13,705,216 | 13,713,608 | 1.00x | 1.0006 | EXACT | NO_COMPUTATIONAL_REDUCTION |

### STAGE 3 SCALING RESULTS TABLE (N = 2 to 65,536)

| Tier / Workload | N | Independent Work | Shared Work | Residual Work | Overhead | Total Work | CCR | mu(N) | Status |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| Tier 1 N-body | 2 | 1,408 | 2,500 | 70 | 18 | 2,588 | 0.5440x | 1.0000 | OVERHEAD_DOMINATED |
| Tier 1 N-body | 4 | 2,816 | 2,500 | 140 | 26 | 2,666 | 1.0563x | 0.0554 | ACCEPTED |
| Tier 1 N-body | 16 | 11,264 | 2,500 | 560 | 74 | 3,134 | 3.5941x | 0.0554 | ACCEPTED |
| Tier 1 N-body | 256 | 180,224 | 2,500 | 8,960 | 722 | 12,182 | 14.7943x | 0.0536 | ACCEPTED |
| Tier 1 N-body | 4,096 | 2,883,584 | 2,500 | 143,360 | 8,402 | 154,262 | 18.6928x | 0.0526 | ACCEPTED |
| Tier 1 N-body | 65,536 | 46,137,344 | 2,500 | 2,293,760 | 131,282 | 2,427,542 | 19.0058x | 0.0526 | ACCEPTED |
| Tier 2 FDTD | 2 | 24,384 | 11,936 | 2,624 | 88 | 14,648 | 1.6647x | 1.0000 | ACCEPTED |
| Tier 2 FDTD | 4 | 48,768 | 11,936 | 5,248 | 156 | 17,340 | 2.8125x | 0.1104 | ACCEPTED |
| Tier 2 FDTD | 16 | 195,072 | 11,936 | 20,992 | 564 | 33,492 | 5.8244x | 0.1104 | ACCEPTED |
| Tier 2 FDTD | 256 | 3,121,152 | 11,936 | 335,872 | 8,412 | 356,220 | 8.7619x | 0.1103 | ACCEPTED |
| Tier 2 FDTD | 4,096 | 49,938,432 | 11,936 | 5,373,952 | 131,292 | 5,517,180 | 9.0514x | 0.1102 | ACCEPTED |
| Tier 2 FDTD | 65,536 | 799,014,912 | 11,936 | 85,983,232 | 2,097,372 | 88,092,540 | 9.0702x | 0.1102 | ACCEPTED |
| Tier 3 SHA-256d | 2 | 6,692 | 0 | 6,692 | 8 | 6,700 | 0.9988x | 1.0000 | NO_COMPUTATIONAL_REDUCTION |
| Tier 3 SHA-256d | 4 | 13,384 | 0 | 13,384 | 16 | 13,400 | 0.9988x | 1.0012 | NO_COMPUTATIONAL_REDUCTION |
| Tier 3 SHA-256d | 16 | 53,536 | 0 | 53,536 | 64 | 53,600 | 0.9988x | 1.0012 | NO_COMPUTATIONAL_REDUCTION |
| Tier 3 SHA-256d | 256 | 856,576 | 0 | 856,576 | 712 | 857,288 | 0.9992x | 1.0008 | NO_COMPUTATIONAL_REDUCTION |
| Tier 3 SHA-256d | 4,096 | 13,705,216 | 0 | 13,705,216 | 8,392 | 13,713,608 | 0.9994x | 1.0006 | NO_COMPUTATIONAL_REDUCTION |
| Tier 3 SHA-256d | 65,536 | 219,283,456 | 0 | 219,283,456 | 131,272 | 219,414,728 | 0.9994x | 1.0006 | NO_COMPUTATIONAL_REDUCTION |