# Stage 67: Cross-Header Invariant Discovery

- **Outcome:** `PASS`
- **Hypothesis Status:** `FALSIFIED`
- **Headers Tested:** 6
- **Candidates Verified:** 24
- **Exactness Verified:** `True` (0 digest mismatches, 0 schedule mismatches)
- **Additional Ops Saved Beyond Stage 57/61/64:** `0`

## Findings
All 19 header-dependent precomputation fields had 6/6 distinct values across the 6 Bitcoin headers (new invariants found: 0). Midstate pairwise Hamming distance averaged 48.78%. Universal padding constants are already pre-folded. Additional arithmetic ops saved beyond Stage 57/61/64: 0 (FALSIFIED).

### Pairwise Midstate Hamming Ratio
- Pairs: 15
- Mean: 0.48776
- Range: [0.421875, 0.535156]
