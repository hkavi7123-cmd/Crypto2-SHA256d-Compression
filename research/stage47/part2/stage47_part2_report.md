# Stage 47 Part 2: Early-Exit Computational Predicate Test

- N values: [16, 64, 256, 1024]
- candidates: 1360
- full canonical SHA work: 9,563,520
- early-exit SHA work: 9,554,000
- SHA work saved: 9,520
- early-exit overhead: 2,720
- net work saved after overhead: 6,800
- optimized-path CCF: 1.000711541
- total experimental work, including oracle checks: 19,121,600
- scaling alpha: 1.000000
- predicate mismatches / FP / FN: 0 / 0 / 0
- exact: True

## Early-Exit Proof

- round_level_exit: No decision is made before all 64 rounds of the second SHA-256 compression. Its final digest words are the corresponding post-round state words plus IV feed-forward; intermediate-round words are not those final outputs.
- word_0_exit: After round 64, final digest word 0 is IV[0] + state[0] modulo 2^32. If nonzero, the high-64-zero target predicate is FALSE regardless of every other output word; the remaining seven feed-forward additions cannot change it.
- word_1_exit: Only when final word 0 is zero is word 1 computed. If nonzero, the predicate is FALSE; the remaining six feed-forward additions cannot change either checked word. If both are zero, the predicate is TRUE because the target is 2^192 - 1.
- scope: All message schedules and all 64 rounds in all three SHA-256 compressions are executed. Only unused final feed-forward additions are skipped.

## Per-N Measurements

- N=16: canonical SHA=112,512, early SHA=112,400, saved=112, overhead=32, net saved=80, CCF=1.000711541, word-1 checks=0.000000%, mismatches=0, FP=0, FN=0
- N=64: canonical SHA=450,048, early SHA=449,600, saved=448, overhead=128, net saved=320, CCF=1.000711541, word-1 checks=0.000000%, mismatches=0, FP=0, FN=0
- N=256: canonical SHA=1,800,192, early SHA=1,798,400, saved=1,792, overhead=512, net saved=1,280, CCF=1.000711541, word-1 checks=0.000000%, mismatches=0, FP=0, FN=0
- N=1024: canonical SHA=7,200,768, early SHA=7,193,600, saved=7,168, overhead=2,048, net saved=5,120, CCF=1.000711541, word-1 checks=0.000000%, mismatches=0, FP=0, FN=0
