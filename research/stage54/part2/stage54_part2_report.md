# Stage 54 Part 2: Differential State Automaton Component Factorization

- Headers tested: 2
- Candidates tested: 512
- Differential components tested: 524,288
- Reusable component classes: 1,024
- Largest reusable component class size: 512
- Candidates represented by reusable components: 512
- Gross SHA-256 operations saved: 0
- Factorization / setup overhead: 524,288
- Net SHA-256 operations eliminated: -524,288
- Canonical baseline work: 2,404,944
- Canonical oracle verification work: 3,604,992
- Total experimental work: 6,534,224
- Cumulative Compression Factor (CCF): 0.368053
- Alpha measured: None
- State mismatches: 0
- Digest mismatches: 0
- Predicate mismatches: 0
- False Positives (FP): 0
- False Negatives (FN): 0
- Exact: True

## Per-Header Summary

| Template | Candidates | Components Tested | Shift Component Matches | Digest Mismatches |
|---|---:|---:|---:|---:|
| genesis | 256 | 262,144 | 196,608 | 0 |
| block1 | 256 | 262,144 | 196,608 | 0 |

Evaluated 524,288 word-level differential components across 512 candidates. 6/8 register-shift components follow exact trivial copy rules, but non-linear updates (A, E) vary per candidate. Zero SHA-256 operations eliminated. Net eliminated ops = -524,288 (accounting for 524,288 overhead ops). CCF = 0.368053.
