# Stage 52 Part 2: Nonce-Domain Adaptive Subspace Compression

- Headers tested: 2
- Candidates tested: 512
- Total adaptive subspaces (nodes): 34
- Homogeneous subspaces: 18
- Heterogeneous subspaces: 16
- Maximum recursion depth: 8
- Largest final homogeneous subspace: 128
- Candidates covered by homogeneous subspaces: 512
- Reusable SHA-256 operations: 0
- Gross SHA-256 operations eliminated: 0
- Partition construction overhead: 12,390
- Net SHA-256 operations eliminated: -12,390
- Canonical baseline work: 2,404,944
- Canonical oracle verification work: 3,604,992
- Total experimental work: 6,022,326
- Cumulative Compression Factor (CCF): 0.399338
- Alpha measured: None
- Predicate mismatches: 0
- State mismatches: 0
- Digest mismatches: 0
- False Positives (FP): 0
- False Negatives (FN): 0
- Exact: True

## Per-Order Summary

| Template | Bit Order Strategy | Total Subspaces | Homogeneous | Heterogeneous | Max Depth | Largest Homogeneous | Covered Candidates | Partition Ops |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| genesis | low_to_high | 17 | 9 | 8 | 8 | 128 | 256 | 2,065 |
| genesis | high_to_low | 17 | 9 | 8 | 8 | 128 | 256 | 2,065 |
| genesis | alternating_ends | 17 | 9 | 8 | 8 | 128 | 256 | 2,065 |
| block1 | low_to_high | 17 | 9 | 8 | 8 | 128 | 256 | 2,065 |
| block1 | high_to_low | 17 | 9 | 8 | 8 | 128 | 256 | 2,065 |
| block1 | alternating_ends | 17 | 9 | 8 | 8 | 128 | 256 | 2,065 |

Adaptive partitioning pruned trees down to 34 nodes across 2 headers (18 homogeneous, 16 heterogeneous). Max recursion depth = 8, covering 512/512 candidates. Zero SHA-256 operations eliminated. Net eliminated ops = -12390 (accounting for 12390 overhead ops). CCF = 0.399338.
