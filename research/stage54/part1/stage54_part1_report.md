# Stage 54 Part 1: Differential State Automaton Test

- Headers tested: 2
- Candidates tested: 512
- Transition points / checkpoints evaluated: 66,560
- Unique differential states: 66,560
- Unique differential transitions: 65,536
- Repeated differential-transition classes: 0
- Largest reusable class size: 1
- Candidates represented by reusable classes: 0
- SHA-256 operations actually eliminated: 0
- Candidate trace generation / canonical baseline work: 2,404,944
- Canonical oracle verification work: 3,604,992
- Differential automaton state work: 66,560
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

| Template | Candidates | Checkpoints Evaluated | Unique Diff States | Unique Diff Transitions | Repeated Classes | Largest Class | Reusable Candidates | Digest Mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| genesis | 256 | 33,280 | 33,280 | 32,768 | 0 | 1 | 0 | 0 |
| block1 | 256 | 33,280 | 33,280 | 32,768 | 0 | 1 | 0 | 0 |

Evaluated complete differential states (registers + remaining schedule) across 512 candidates and 130 round checkpoints (66,560 diff states, 65,536 diff transitions). Zero differential-transition classes repeat across candidates. Zero SHA-256 operations eliminated. CCF = 0.395778.
