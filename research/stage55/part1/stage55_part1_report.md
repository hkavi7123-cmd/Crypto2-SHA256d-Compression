# Stage 55 Part 1: Message-Schedule Factorization

- Headers tested: 2
- Candidates tested: 512
- Schedule words evaluated: 65,536
- Reusable intermediate groups: 4
- Largest reusable group size: 256
- Schedule operations eliminated: 14,280
- Total SHA-256 operations eliminated: 14,280
- Canonical baseline work: 2,404,944
- Factorized execution work: 2,390,720
- Canonical oracle verification work: 3,604,992
- Total experimental work: 6,061,248
- Factorized engine CCF: 1.005950
- Total experimental CCF: 0.396774
- Alpha measured: 0.994086
- Schedule reconstruction mismatches: 0
- State mismatches: 0
- Digest mismatches: 0
- Predicate mismatches: 0
- False Positives (FP): 0
- False Negatives (FN): 0
- Exact: True

## Per-Header Summary

| Template | Candidates | Schedule Words Evaluated | Factorized Words/Candidate | Reusable Groups | Largest Group | Schedule Ops Eliminated | Digest Mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|
| genesis | 256 | 32,768 | 2 | 2 | 256 | 7,140 | 0 |
| block1 | 256 | 32,768 | 2 | 2 | 256 | 7,140 | 0 |

Successfully factorized 2 Chunk-2 schedule words (W[16] and W[17]) into header-level pre-computations across 512 candidates. Eliminated 14,280 actual SHA-256 schedule operations (28 ops saved per non-reference candidate). Factorized engine CCF = 1.005950, alpha = 0.994086 (< 1.0). Zero schedule reconstruction, state, digest, or predicate mismatches.
