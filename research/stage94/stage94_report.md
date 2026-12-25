# Stage 94: Critical-Path & Roofline Model

- **Outcome:** `PASS`
- **Hypothesis Status:** `VERIFIED NO-GAIN`

Stage 70 arithmetic intensity is 110.8 ops/byte (cached midstate, 36 B I/O) or 35.6 ops/byte (full header, 112 B I/O), placing SHA-256d deeply in the compute/latency-bound regime (serial depth ~750 unit ops across 125 active rounds).
