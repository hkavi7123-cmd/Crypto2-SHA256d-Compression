# Stage 52 Part 1: Exact Nonce-Domain Subspace Partitioning

- Header templates / partition trees: 2 / 6
- Initial cube: 8 nonce bits (256 candidates per header)
- Candidate trace generation / same-model baseline: 2,404,944
- Partition construction / predicate classification: 15,354 / 10,758
- Exact-signature indexing / canonical oracle verification: 33,177,600 / 3,604,992
- Total work / CCF: 39,213,648 / 0.061329
- Maximum observed single-partition reuse potential: 27,030
- SHA work actually eliminated: 0
- Digest/predicate mismatches / FP / FN: 0 / 0 / 0 / 0
- Exact: True

## genesis / low_to_high

- Bit order: [0, 1, 2, 3, 4, 5, 6, 7]
- Subspaces across all depths: 511
- Partition construction work: 2,559
- Predicate classification / signature index work: 1,793 / 5,529,600

| Depth | Subspaces | Size histogram | Homogeneous | Heterogeneous | Shared schedule/round/feed-forward classes | Potential SHA work |
|---:|---:|---|---:|---:|---|---:|
| 0 | 1 | {'256': 1} | 0 | 1 | 2/3/0 | 27,030* |
| 1 | 2 | {'128': 2} | 1 | 1 | 4/6/0 | 26,924* |
| 2 | 4 | {'64': 4} | 3 | 1 | 8/12/0 | 26,712* |
| 3 | 8 | {'32': 8} | 7 | 1 | 16/24/0 | 26,288* |
| 4 | 16 | {'16': 16} | 15 | 1 | 32/48/0 | 25,440* |
| 5 | 32 | {'8': 32} | 31 | 1 | 64/96/0 | 23,744* |
| 6 | 64 | {'4': 64} | 63 | 1 | 128/192/0 | 20,352* |
| 7 | 128 | {'2': 128} | 127 | 1 | 256/384/0 | 13,568* |
| 8 | 256 | {'1': 256} | 256 | 0 | 0/0/0 | 0* |

*Potential is a post-hoc signature count; no SHA work was actually eliminated.

## genesis / high_to_low

- Bit order: [7, 6, 5, 4, 3, 2, 1, 0]
- Subspaces across all depths: 511
- Partition construction work: 2,559
- Predicate classification / signature index work: 1,793 / 5,529,600

| Depth | Subspaces | Size histogram | Homogeneous | Heterogeneous | Shared schedule/round/feed-forward classes | Potential SHA work |
|---:|---:|---|---:|---:|---|---:|
| 0 | 1 | {'256': 1} | 0 | 1 | 2/3/0 | 27,030* |
| 1 | 2 | {'128': 2} | 1 | 1 | 4/6/0 | 26,924* |
| 2 | 4 | {'64': 4} | 3 | 1 | 8/12/0 | 26,712* |
| 3 | 8 | {'32': 8} | 7 | 1 | 16/24/0 | 26,288* |
| 4 | 16 | {'16': 16} | 15 | 1 | 32/48/0 | 25,440* |
| 5 | 32 | {'8': 32} | 31 | 1 | 64/96/0 | 23,744* |
| 6 | 64 | {'4': 64} | 63 | 1 | 128/192/0 | 20,352* |
| 7 | 128 | {'2': 128} | 127 | 1 | 256/384/0 | 13,568* |
| 8 | 256 | {'1': 256} | 256 | 0 | 0/0/0 | 0* |

*Potential is a post-hoc signature count; no SHA work was actually eliminated.

## genesis / alternating_ends

- Bit order: [0, 7, 1, 6, 2, 5, 3, 4]
- Subspaces across all depths: 511
- Partition construction work: 2,559
- Predicate classification / signature index work: 1,793 / 5,529,600

| Depth | Subspaces | Size histogram | Homogeneous | Heterogeneous | Shared schedule/round/feed-forward classes | Potential SHA work |
|---:|---:|---|---:|---:|---|---:|
| 0 | 1 | {'256': 1} | 0 | 1 | 2/3/0 | 27,030* |
| 1 | 2 | {'128': 2} | 1 | 1 | 4/6/0 | 26,924* |
| 2 | 4 | {'64': 4} | 3 | 1 | 8/12/0 | 26,712* |
| 3 | 8 | {'32': 8} | 7 | 1 | 16/24/0 | 26,288* |
| 4 | 16 | {'16': 16} | 15 | 1 | 32/48/0 | 25,440* |
| 5 | 32 | {'8': 32} | 31 | 1 | 64/96/0 | 23,744* |
| 6 | 64 | {'4': 64} | 63 | 1 | 128/192/0 | 20,352* |
| 7 | 128 | {'2': 128} | 127 | 1 | 256/384/0 | 13,568* |
| 8 | 256 | {'1': 256} | 256 | 0 | 0/0/0 | 0* |

*Potential is a post-hoc signature count; no SHA work was actually eliminated.

## block1 / low_to_high

- Bit order: [0, 1, 2, 3, 4, 5, 6, 7]
- Subspaces across all depths: 511
- Partition construction work: 2,559
- Predicate classification / signature index work: 1,793 / 5,529,600

| Depth | Subspaces | Size histogram | Homogeneous | Heterogeneous | Shared schedule/round/feed-forward classes | Potential SHA work |
|---:|---:|---|---:|---:|---|---:|
| 0 | 1 | {'256': 1} | 0 | 1 | 2/3/0 | 27,030* |
| 1 | 2 | {'128': 2} | 1 | 1 | 4/6/0 | 26,924* |
| 2 | 4 | {'64': 4} | 3 | 1 | 8/12/0 | 26,712* |
| 3 | 8 | {'32': 8} | 7 | 1 | 16/24/0 | 26,288* |
| 4 | 16 | {'16': 16} | 15 | 1 | 32/48/0 | 25,440* |
| 5 | 32 | {'8': 32} | 31 | 1 | 64/96/0 | 23,744* |
| 6 | 64 | {'4': 64} | 63 | 1 | 128/192/0 | 20,352* |
| 7 | 128 | {'2': 128} | 127 | 1 | 256/384/0 | 13,568* |
| 8 | 256 | {'1': 256} | 256 | 0 | 0/0/0 | 0* |

*Potential is a post-hoc signature count; no SHA work was actually eliminated.

## block1 / high_to_low

- Bit order: [7, 6, 5, 4, 3, 2, 1, 0]
- Subspaces across all depths: 511
- Partition construction work: 2,559
- Predicate classification / signature index work: 1,793 / 5,529,600

| Depth | Subspaces | Size histogram | Homogeneous | Heterogeneous | Shared schedule/round/feed-forward classes | Potential SHA work |
|---:|---:|---|---:|---:|---|---:|
| 0 | 1 | {'256': 1} | 0 | 1 | 2/3/0 | 27,030* |
| 1 | 2 | {'128': 2} | 1 | 1 | 4/6/0 | 26,924* |
| 2 | 4 | {'64': 4} | 3 | 1 | 8/12/0 | 26,712* |
| 3 | 8 | {'32': 8} | 7 | 1 | 16/24/0 | 26,288* |
| 4 | 16 | {'16': 16} | 15 | 1 | 32/48/0 | 25,440* |
| 5 | 32 | {'8': 32} | 31 | 1 | 64/96/0 | 23,744* |
| 6 | 64 | {'4': 64} | 63 | 1 | 128/192/0 | 20,352* |
| 7 | 128 | {'2': 128} | 127 | 1 | 256/384/0 | 13,568* |
| 8 | 256 | {'1': 256} | 256 | 0 | 0/0/0 | 0* |

*Potential is a post-hoc signature count; no SHA work was actually eliminated.

## block1 / alternating_ends

- Bit order: [0, 7, 1, 6, 2, 5, 3, 4]
- Subspaces across all depths: 511
- Partition construction work: 2,559
- Predicate classification / signature index work: 1,793 / 5,529,600

| Depth | Subspaces | Size histogram | Homogeneous | Heterogeneous | Shared schedule/round/feed-forward classes | Potential SHA work |
|---:|---:|---|---:|---:|---|---:|
| 0 | 1 | {'256': 1} | 0 | 1 | 2/3/0 | 27,030* |
| 1 | 2 | {'128': 2} | 1 | 1 | 4/6/0 | 26,924* |
| 2 | 4 | {'64': 4} | 3 | 1 | 8/12/0 | 26,712* |
| 3 | 8 | {'32': 8} | 7 | 1 | 16/24/0 | 26,288* |
| 4 | 16 | {'16': 16} | 15 | 1 | 32/48/0 | 25,440* |
| 5 | 32 | {'8': 32} | 31 | 1 | 64/96/0 | 23,744* |
| 6 | 64 | {'4': 64} | 63 | 1 | 128/192/0 | 20,352* |
| 7 | 128 | {'2': 128} | 127 | 1 | 256/384/0 | 13,568* |
| 8 | 256 | {'1': 256} | 256 | 0 | 0/0/0 | 0* |

*Potential is a post-hoc signature count; no SHA work was actually eliminated.

Predicate homogeneity is exact within each reported subspace. Post-hoc operation-signature matches are not credited as savings; actual SHA work eliminated by this experiment is zero.
