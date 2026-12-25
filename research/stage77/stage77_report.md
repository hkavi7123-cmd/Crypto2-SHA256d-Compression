# Stage 77: Non-Linear Carry-Propagation Bound Analysis

- **Outcome:** `PASS`
- **Hypothesis Status:** `FALSIFIED`

Carry masks changed on 97.65% of consecutive nonce pairs by Round 4, with MSB carry rate 100.0% and peak carry run up to 27 bits. Dynamic carry propagation prevents truncating 32-bit additions (0 ops saved, FALSIFIED).
