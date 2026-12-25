# Stage 53 Part 2: Exact State-Transition Equivalence with Reduced States

- Headers tested: 2
- Candidates tested: 512
- Reduced-state definitions tested: 3
- Transition points / checkpoints evaluated: 66,560
- Candidate groups formed: 64,010
- Groups containing multiple candidates: 10
- Largest reusable group size: 256
- Candidates covered by reusable groups: 512
- SHA-256 operations eliminated: 0
- Grouping / reconstruction overhead: 66,560
- Net operations eliminated: -66,560
- Canonical baseline work: 2,404,944
- Canonical oracle verification work: 3,604,992
- Total experimental work: 6,076,496
- Cumulative Compression Factor (CCF): 0.395778
- Alpha measured: None
- State mismatches: 0
- Digest mismatches: 0
- Predicate mismatches: 0
- False Positives (FP): 0
- False Negatives (FN): 0
- Exact: True

## Per-Header Summary

| Template | Candidates | Checkpoints Evaluated | Reduced State Groups | Groups > 1 | Largest Group | Reusable Candidates | Digest Mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|
| genesis | 256 | 33,280 | 32,005 | 5 | 256 | 256 | 0 |
| block1 | 256 | 33,280 | 32,005 | 5 | 256 | 256 | 0 |

Evaluated 3 reduced-state definitions across 512 candidates and 130 checkpoints (66,560 state evaluations). Minimal active recurrence states (registers + 16-word active schedule window) are mathematically sufficient but yield zero multi-candidate groups. Zero SHA-256 operations eliminated. Net eliminated ops = -66,560 (accounting for 66,560 overhead ops). CCF = 0.395778.
