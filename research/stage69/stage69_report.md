# Stage 69: Carry-Chain Algebra

- **Outcome:** `PASS`
- **Hypothesis Status:** `FALSIFIED`
- **Candidates Evaluated:** 256
- **False Grouping Classes:** 136 / 184
- **Exact R3 Carry -> Divergent R5 States:** 28
- **Additional Ops Saved:** `0`

## Findings
Across 256 nonces, Rounds 3..7 produced 184 coarse carry classes of which 136 falsely grouped divergent future round states. Even identical exact carry masks at Round 3 produced 28 divergent Round 5 states. Mean carry bits set per 32-bit addition: [9.64, 20.71, 17.41, 11.1, 8.9]. Carry-class reuse eliminates 0 exact arithmetic operations (FALSIFIED).
