# Stage 51 Part 1: Full-Predicate Nonce-Cube ANF Test

- Templates / candidates: 2 / 512
- Cube width: 8 nonce bits (256 candidates per template)
- Total ANF monomials across templates: 144
- Maximum algebraic degree: 8
- Canonical accepting predicates: 2
- Möbius construction work: 2,048
- Canonical label-generation work: 2,404,944
- Coefficient/degree/monomial-plan/target setup: 974
- ANF evaluation work: 119,808
- Nonce-bit extraction work: 4,096
- Verification work: 512
- Same-model canonical baseline / total experiment: 2,404,944 / 2,528,286
- Work saved / CCF: -123,342 / 0.951215
- Predicate mismatches / FP / FN: 0 / 0 / 0
- Exact: True

## Per-Template Results

- genesis: nBits=0x1d00ffff, nonce base=0x7c2bac00, accepts=1/256, monomials=16, degree=8, representation=256 dense bits / 128 sparse-list bits
  Work: baseline=1,202,472, construction=1,203,827 (oracle labels + Möbius + support/plan/setup), ANF evaluation=19,968 (78 ops/candidate), verification=256, total=1,224,051, CCF=0.982371, mismatches=0, FP=0, FN=0
- block1: nBits=0x1d00ffff, nonce base=0x9962e300, accepts=1/256, monomials=128, degree=8, representation=256 dense bits / 1024 sparse-list bits
  Work: baseline=1,202,472, construction=1,204,139 (oracle labels + Möbius + support/plan/setup), ANF evaluation=99,840 (390 ops/candidate), verification=256, total=1,304,235, CCF=0.921975, mismatches=0, FP=0, FN=0

## Interpretation

Exact ANF construction and evaluation are measured on exhaustive 8-bit nonce cubes only. No conclusion is extrapolated to other nonces, headers, or the full 32-bit nonce domain.
A coefficient vector or sparse term list is a representation metric only. The reported experiment charges the canonical SHA-256d work needed to obtain labels before applying the ANF.
