# Stage 49 Part 1: Bidirectional / Meet-in-the-Middle Compression Discovery

- N values: [16, 64, 256, 1024]
- Split rounds per compression: [16, 32, 48]
- Same-model canonical baseline: 6,385,056
- Forward shared / candidate work: 9,376 / 6,789,120
- Backward shared / candidate work: 0 / 6,854,400
- Middle-state representation: 4,177,920 bits
- Matching/indexing / reconstruction / verification: 81,600 / 6,854,400 / 206,720
- Total work / CCF: 27,301,856 / 0.233868936
- Work saved / SHA operations eliminated: -20,916,800 / 0
- Scaling alpha: 1.000000
- Reusable middle structures: 0
- Forward/backward/final/digest mismatches: 0 / 0 / 0 / 0
- FP / FN / exact: 0 / 0 / True

## Per-N Summary

- N=16: baseline=77,352, total=323,432, CCF=0.239160009, middle bits=49,152, reusable structures=0, exact=True
  Round 16 pass1_candidate_block: unique state+suffix-schedule pairs=16/16, reusable duplicate members=0
  Round 16 pass2_digest_block: unique state+suffix-schedule pairs=16/16, reusable duplicate members=0
  Round 32 pass1_candidate_block: unique state+suffix-schedule pairs=16/16, reusable duplicate members=0
  Round 32 pass2_digest_block: unique state+suffix-schedule pairs=16/16, reusable duplicate members=0
  Round 48 pass1_candidate_block: unique state+suffix-schedule pairs=16/16, reusable duplicate members=0
  Round 48 pass2_digest_block: unique state+suffix-schedule pairs=16/16, reusable duplicate members=0
- N=64: baseline=302,376, total=1,286,696, CCF=0.235001896, middle bits=196,608, reusable structures=0, exact=True
  Round 16 pass1_candidate_block: unique state+suffix-schedule pairs=64/64, reusable duplicate members=0
  Round 16 pass2_digest_block: unique state+suffix-schedule pairs=64/64, reusable duplicate members=0
  Round 32 pass1_candidate_block: unique state+suffix-schedule pairs=64/64, reusable duplicate members=0
  Round 32 pass2_digest_block: unique state+suffix-schedule pairs=64/64, reusable duplicate members=0
  Round 48 pass1_candidate_block: unique state+suffix-schedule pairs=64/64, reusable duplicate members=0
  Round 48 pass2_digest_block: unique state+suffix-schedule pairs=64/64, reusable duplicate members=0
- N=256: baseline=1,202,472, total=5,139,752, CCF=0.233955257, middle bits=786,432, reusable structures=0, exact=True
  Round 16 pass1_candidate_block: unique state+suffix-schedule pairs=256/256, reusable duplicate members=0
  Round 16 pass2_digest_block: unique state+suffix-schedule pairs=256/256, reusable duplicate members=0
  Round 32 pass1_candidate_block: unique state+suffix-schedule pairs=256/256, reusable duplicate members=0
  Round 32 pass2_digest_block: unique state+suffix-schedule pairs=256/256, reusable duplicate members=0
  Round 48 pass1_candidate_block: unique state+suffix-schedule pairs=256/256, reusable duplicate members=0
  Round 48 pass2_digest_block: unique state+suffix-schedule pairs=256/256, reusable duplicate members=0
- N=1024: baseline=4,802,856, total=20,551,976, CCF=0.233693150, middle bits=3,145,728, reusable structures=0, exact=True
  Round 16 pass1_candidate_block: unique state+suffix-schedule pairs=1024/1024, reusable duplicate members=0
  Round 16 pass2_digest_block: unique state+suffix-schedule pairs=1024/1024, reusable duplicate members=0
  Round 32 pass1_candidate_block: unique state+suffix-schedule pairs=1024/1024, reusable duplicate members=0
  Round 32 pass2_digest_block: unique state+suffix-schedule pairs=1024/1024, reusable duplicate members=0
  Round 48 pass1_candidate_block: unique state+suffix-schedule pairs=1024/1024, reusable duplicate members=0
  Round 48 pass2_digest_block: unique state+suffix-schedule pairs=1024/1024, reusable duplicate members=0

## Carry Analysis

- N=16 pass1_candidate_block: carry-mask differences vs nonce 0: schedule=1672, rounds=6169, feed-forward=120
- N=16 pass2_digest_block: carry-mask differences vs nonce 0: schedule=1847, rounds=6547, feed-forward=120
- N=64 pass1_candidate_block: carry-mask differences vs nonce 0: schedule=7023, rounds=25908, feed-forward=504
- N=64 pass2_digest_block: carry-mask differences vs nonce 0: schedule=7762, rounds=27503, feed-forward=504
- N=256 pass1_candidate_block: carry-mask differences vs nonce 0: schedule=28402, rounds=104949, feed-forward=2040
- N=256 pass2_digest_block: carry-mask differences vs nonce 0: schedule=31429, rounds=111310, feed-forward=2040
- N=1024 pass1_candidate_block: carry-mask differences vs nonce 0: schedule=114142, rounds=421263, feed-forward=8183
- N=1024 pass2_digest_block: carry-mask differences vs nonce 0: schedule=126079, rounds=446529, feed-forward=8184

Exact inversion reconstructs each tested middle state, but endpoint generation, per-candidate inverse rounds, and reconstruction add work. No SHA-256 operation reduction is credited absent a measured reduction.
