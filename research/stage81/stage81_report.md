# Stage 81: Byte-Order & Register Allocation

- **Outcome:** `PASS`
- **Hypothesis Status:** `VERIFIED NO-GAIN`

Rolling 16-word schedule reduces live working set from 74 words (296 B) to 26 words (104 B, -64.86%). Bitwise bswap averaged 3.540 ms vs 2.013 ms (to_bytes) and 1.733 ms (struct) per 4,096 nonces. Per-candidate SHA-256d arithmetic ops unchanged (0 ops saved, VERIFIED NO-GAIN).
