# Stage 82: Loop Unrolling & Instruction Scheduling

- **Outcome:** `PASS`
- **Hypothesis Status:** `VERIFIED NO-GAIN`

Mean runtime for 128 SHA-256d candidates: rolled=72.44 ms, 4x unrolled=75.11 ms, 8x inlined=71.57 ms (1.01x Python dispatch speedup from removing function-call overhead). Arithmetic operations per candidate remain unchanged (0 ops saved, VERIFIED NO-GAIN).
