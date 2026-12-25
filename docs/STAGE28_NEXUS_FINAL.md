# STAGE 28 — NEXUS NONCE-FAMILY EXACT UNIFIED STATE ENGINE: FINAL SUMMARY

```text
STAGE 28 RESULT

NEXUS STATUS:
FALSIFIED

Largest validated N:
16,777,216

Q(N):
16,777,215

Q/N:
1.000000

Measured alpha:
0.999842

CCF:
0.9913×

Package ECF:
62.93× (30-trial median)

Energy/hash:
2.234271e-07 J/hash (30-trial median)

Peak RAM:
10.16 MB

Exact candidates:
1,000,000

FP:
0

FN:
0

Mismatches:
0

100×:
NOT ACHIEVED

Reason:
Cryptographic avalanche in SHA-256d ensures that every distinct nonce produces a unique internal state trajectory after round 8. Consequently, Q(N) = N - 1 (rho(N) = 1.000000) and transition objects do not repeat. Full computational accounting shows that residual extraction and exact state reconstruction add >= 8 operations per candidate, resulting in linear scaling (alpha = 0.999842, R^2 = 1.000000) with CCF = 0.9913x (< 1.0x). NEXUS is falsified as sublinear computational compression. Physical execution remains bounded by the 8.63 W SoC uncore power floor, achieving 62.93x median / 79.60x peak package ECF (with active core silicon PP0 reaching 99.19x median / 144.83x peak ECF).
```
