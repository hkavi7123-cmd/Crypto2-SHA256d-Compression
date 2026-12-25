# Stage 48 Part 1: Algebraic/Differential Operator Composition Discovery

- Candidate sets: [16, 64, 256, 1024]
- Candidates / adjacent pairs: 1360 / 1356
- Exact pairwise XOR/add operator size: 280 bits per 256-bit state delta (including opcode tags)
- Same-model canonical baseline: 6,385,056
- Operator construction / application: 19,276,608 / 130,176
- Candidate-specific correction / verification: 97,344 / 151,904
- Total work / CCF: 26,041,088 / 0.245191599
- Work saved / SHA operations eliminated: -19,656,032 / 0
- Scaling alpha: 1.000000
- State mismatches / digest mismatches / FP / FN: 0 / 0 / 0 / 0
- Exactness gate: True

## Per-N Measurements

- N=16: pairs=15, baseline=77,352, total=310,208, CCF=0.249355271, exact=True
  Reused XOR/add state mismatched words=112/112; rotation/shift/Ch/Maj mismatched words=120
  Carry-sensitive XOR differential failures: schedule=3510, round=12695, feed-forward=240
- N=64: pairs=63, baseline=302,376, total=1,228,736, CCF=0.246087036, exact=True
  Reused XOR/add state mismatched words=496/496; rotation/shift/Ch/Maj mismatched words=504
  Carry-sensitive XOR differential failures: schedule=14751, round=53326, feed-forward=1007
- N=256: pairs=255, baseline=1,202,472, total=4,902,848, CCF=0.245259898, exact=True
  Reused XOR/add state mismatched words=2032/2032; rotation/shift/Ch/Maj mismatched words=2040
  Carry-sensitive XOR differential failures: schedule=59707, round=215834, feed-forward=4077
- N=1024: pairs=1023, baseline=4,802,856, total=19,599,296, CCF=0.245052475, exact=True
  Reused XOR/add state mismatched words=8176/8176; rotation/shift/Ch/Maj mismatched words=8184
  Carry-sensitive XOR differential failures: schedule=239595, round=865881, feed-forward=16363

## Interpretation

Pair-specific exact deltas reconstruct states but require canonical target states to construct. Reusable operators and nonlinear/carry-sensitive propagation are tested independently; no SHA-256 operation is credited as eliminated unless work is actually avoided.
A pair-specific XOR/add delta is an exact encoding of the observed difference, not a predictive shortcut: constructing it requires the canonical target state. Reusing the first pair's operator fails on later candidates and requires candidate-specific corrections. Carry-sensitive XOR propagation failures are counted per addition site.
