# Stage 51 Part 2: ANF Scaling and Sparsity Test

- Header templates: 2
- Cube sizes: [8, 10, 12] nonce bits
- Total candidate evaluations: 10,752
- Total monomials by cube size: {'8': 144, '10': 192, '12': 576}
- Canonical label generation / Möbius work: 50,419,440 / 61,440
- ANF application / input extraction / verification: 8,297,472 / 122,880 / 10,752
- Same-model baseline / total work: 50,419,440 / 58,925,718
- Work saved / CCF: -8,506,278 / 0.855644
- Predicate mismatches / FP / FN: 0 / 0 / 0
- Exact: True

## Per-Cube Results

- genesis k=8 N=256: accepts=1, monomials=16, degree=8, representation=256 dense bits / 128 sparse bits, ANF eval=78 ops/candidate, total=1,224,051, baseline=1,202,472, CCF=0.982371, exact=True
- genesis k=10 N=1024: accepts=1, monomials=64, degree=10, representation=1024 dense bits / 640 sparse bits, ANF eval=296 ops/candidate, total=5,113,419, baseline=4,802,856, CCF=0.939265, exact=True
- genesis k=12 N=4096: accepts=1, monomials=64, degree=12, representation=4096 dense bits / 768 sparse bits, ANF eval=300 ops/candidate, total=20,466,253, baseline=19,204,392, CCF=0.938344, exact=True
- block1 k=8 N=256: accepts=1, monomials=128, degree=8, representation=256 dense bits / 1024 sparse bits, ANF eval=390 ops/candidate, total=1,304,235, baseline=1,202,472, CCF=0.921975, exact=True
- block1 k=10 N=1024: accepts=1, monomials=128, degree=10, representation=1024 dense bits / 1280 sparse bits, ANF eval=394 ops/candidate, total=5,213,869, baseline=4,802,856, CCF=0.921169, exact=True
- block1 k=12 N=4096: accepts=1, monomials=512, degree=12, representation=4096 dense bits / 6144 sparse bits, ANF eval=1554 ops/candidate, total=25,603,891, baseline=19,204,392, CCF=0.750058, exact=True

## Monomial-Count Scaling

- genesis: beta=0.500000, R^2=0.750000, measured points=[{'N': 256, 'monomials': 16}, {'N': 1024, 'monomials': 64}, {'N': 4096, 'monomials': 64}], successive ratios=[4.0, 1.0]
- block1: beta=0.500000, R^2=0.750000, measured points=[{'N': 256, 'monomials': 128}, {'N': 1024, 'monomials': 128}, {'N': 4096, 'monomials': 512}], successive ratios=[1.0, 4.0]

Monomial counts and fitted descriptive exponents apply only to the tested 8-, 10-, and 12-bit cubes. No extrapolation to larger cubes or the full nonce space is made.
ANF term count and scaling are measured, not presumed sparse or extrapolated. Dense/sparse storage sizes are descriptive only; all computational costs are charged separately.
