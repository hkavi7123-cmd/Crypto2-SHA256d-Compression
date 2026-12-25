# Stage 57 Part 2: Second-Order Message-Schedule Factorization Scaling

## Executive Summary

- Headers tested: 6
- Batch sizes tested: [16, 64, 256, 1024, 4096]
- Total candidate evaluations: 32,736
- Cumulative net operations eliminated: 4,941,426
- Asymptotic scaling alpha: 0.967797
- Maximum Factorized Engine CCF: 1.033275
- Total reconstruction mismatches: 0
- Total state mismatches: 0
- Total digest mismatches: 0
- Total predicate mismatches: 0
- Total False Positives (FP): 0
- Total False Negatives (FN): 0
- Exactness status: True

## Per-Batch Summary

| Batch Size | Headers | Candidates | FO Setup Ops | SO Setup Ops | Total Setup Ops | Gross Ops Eliminated | Net Ops Eliminated | Baseline Full Work | Factorized Full Work | Engine CCF | Alpha |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 6 | 96 | 168 | 174 | 342 | 14,496 | 14,154 | 464,112 | 449,958 | 1.031456 | 0.969503 |
| 64 | 6 | 384 | 168 | 174 | 342 | 57,984 | 57,642 | 1,814,256 | 1,756,614 | 1.032814 | 0.968228 |
| 256 | 6 | 1,536 | 168 | 174 | 342 | 231,936 | 231,594 | 7,214,832 | 6,983,238 | 1.033164 | 0.967900 |
| 1024 | 6 | 6,144 | 168 | 174 | 342 | 927,744 | 927,402 | 28,817,136 | 27,889,734 | 1.033252 | 0.967818 |
| 4096 | 6 | 24,576 | 168 | 174 | 342 | 3,710,976 | 3,710,634 | 115,226,352 | 111,515,718 | 1.033275 | 0.967797 |

Validated Stage 57 Part 1 second-order factorization scaling across 6 real Bitcoin headers and 5 batch sizes (16 to 4096). Total candidate evaluations: 32,736. Cumulative net SHA-256 operations eliminated across all batch runs: 4,941,426. Scaling alpha drops from 0.969503 at N=16 down to 0.967797 at N=4096. Factorized Engine CCF increases from 1.031456 up to 1.033275 at N=4096. Zero reconstruction, state, digest, or predicate mismatches across all batch sizes.
