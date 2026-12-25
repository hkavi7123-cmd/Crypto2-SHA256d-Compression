# Stage 56 Part 1: Message-Schedule Factorization Validation

- Headers tested: 2
- Candidates tested: 512
- Reusable schedule operations (per header): 28
- Factorization setup operations (total): 56
- Candidate-specific schedule operations: 673,848
- Gross operations eliminated: 14,280
- Setup overhead: 56
- Net operations eliminated: 14,224
- Canonical schedule work: 688,128
- Factorized schedule work: 673,904
- Full SHA-256d baseline work: 2,404,944
- Full SHA-256d factorized work: 2,390,720
- Canonical oracle verification work: 3,604,992
- Schedule verification work: 65,536
- Total experimental work: 6,061,248
- Factorized Engine CCF: 1.005950
- Total Experimental CCF: 0.396774
- Alpha measured: 0.994086
- Reconstruction mismatches: 0
- State mismatches: 0
- Digest mismatches: 0
- Predicate mismatches: 0
- False Positives (FP): 0
- False Negatives (FN): 0
- Exact: True

## Per-Header Summary

| Template | Candidates | Setup Ops | Gross Ops Eliminated | Net Ops Eliminated | Canonical Sched Work | Factorized Sched Work |
|---|---:|---:|---:|---:|---:|---:|
| genesis | 256 | 28 | 7,140 | 7,112 | 344,064 | 336,924 |
| block1 | 256 | 28 | 7,140 | 7,112 | 344,064 | 336,924 |

Independently validated Stage 55 factorization across 512 candidates. Gross schedule ops eliminated: 14,280. Setup overhead: 56. Net SHA-256 operations eliminated: 14,224. Factorized Engine CCF: 1.005950, alpha: 0.994086 (< 1.0). Zero reconstruction, state, digest, or predicate mismatches.
