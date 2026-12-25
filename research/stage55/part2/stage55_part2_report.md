# Stage 55 Part 2: Message-Schedule Factorization Scaling

- Headers tested: 6
- Batch sizes tested: [16, 64, 256, 1024, 4096]
- Total candidate evaluations: 32,736
- Cumulative net operations eliminated: 915,768
- Asymptotic alpha (N=4096): 0.994031
- Maximum Factorized Engine CCF (N=4096): 1.006005
- Total schedule reconstruction mismatches: 0
- Total state mismatches: 0
- Total digest mismatches: 0
- Total predicate mismatches: 0
- Total False Positives (FP): 0
- Total False Negatives (FN): 0
- Exact: True

## Scaling Metrics by Batch Size

| Batch Size (N) | Total Candidates | Canon Sched Work | Fact Sched Work | Reusable Sched Ops | Setup Ops | Cand-Specific Sched Ops | Gross Ops Saved | Net Ops Saved | Canon Baseline Work | Fact Engine Work | Engine CCF | Measured Alpha |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 96 | 129,024 | 126,672 | 168 | 168 | 126,504 | 2,688 | 2,520 | 464,112 | 461,760 | 1.005094 | 0.994932 |
| 64 | 384 | 516,096 | 505,680 | 168 | 168 | 505,512 | 10,752 | 10,584 | 1,814,256 | 1,803,840 | 1.005774 | 0.994259 |
| 256 | 1,536 | 2,064,384 | 2,021,712 | 168 | 168 | 2,021,544 | 43,008 | 42,840 | 7,214,832 | 7,172,160 | 1.005950 | 0.994086 |
| 1024 | 6,144 | 8,257,536 | 8,085,840 | 168 | 168 | 8,085,672 | 172,032 | 171,864 | 28,817,136 | 28,645,440 | 1.005994 | 0.994042 |
| 4096 | 24,576 | 33,030,144 | 32,342,352 | 168 | 168 | 32,342,184 | 688,128 | 687,960 | 115,226,352 | 114,538,560 | 1.006005 | 0.994031 |

## Per-Header Scaling Records

| Header | Batch Size | Setup Ops | Gross Eliminated | Net Eliminated | Canon Sched | Fact Sched |
|---|---:|---:|---:|---:|---:|---:|
| genesis | 16 | 28 | 448 | 420 | 21,504 | 21,084 |
| block1 | 16 | 28 | 448 | 420 | 21,504 | 21,084 |
| block2 | 16 | 28 | 448 | 420 | 21,504 | 21,084 |
| block3 | 16 | 28 | 448 | 420 | 21,504 | 21,084 |
| block4 | 16 | 28 | 448 | 420 | 21,504 | 21,084 |
| block170 | 16 | 28 | 448 | 420 | 21,504 | 21,084 |
| genesis | 64 | 28 | 1,792 | 1,764 | 86,016 | 84,252 |
| block1 | 64 | 28 | 1,792 | 1,764 | 86,016 | 84,252 |
| block2 | 64 | 28 | 1,792 | 1,764 | 86,016 | 84,252 |
| block3 | 64 | 28 | 1,792 | 1,764 | 86,016 | 84,252 |
| block4 | 64 | 28 | 1,792 | 1,764 | 86,016 | 84,252 |
| block170 | 64 | 28 | 1,792 | 1,764 | 86,016 | 84,252 |
| genesis | 256 | 28 | 7,168 | 7,140 | 344,064 | 336,924 |
| block1 | 256 | 28 | 7,168 | 7,140 | 344,064 | 336,924 |
| block2 | 256 | 28 | 7,168 | 7,140 | 344,064 | 336,924 |
| block3 | 256 | 28 | 7,168 | 7,140 | 344,064 | 336,924 |
| block4 | 256 | 28 | 7,168 | 7,140 | 344,064 | 336,924 |
| block170 | 256 | 28 | 7,168 | 7,140 | 344,064 | 336,924 |
| genesis | 1024 | 28 | 28,672 | 28,644 | 1,376,256 | 1,347,612 |
| block1 | 1024 | 28 | 28,672 | 28,644 | 1,376,256 | 1,347,612 |
| block2 | 1024 | 28 | 28,672 | 28,644 | 1,376,256 | 1,347,612 |
| block3 | 1024 | 28 | 28,672 | 28,644 | 1,376,256 | 1,347,612 |
| block4 | 1024 | 28 | 28,672 | 28,644 | 1,376,256 | 1,347,612 |
| block170 | 1024 | 28 | 28,672 | 28,644 | 1,376,256 | 1,347,612 |
| genesis | 4096 | 28 | 114,688 | 114,660 | 5,505,024 | 5,390,364 |
| block1 | 4096 | 28 | 114,688 | 114,660 | 5,505,024 | 5,390,364 |
| block2 | 4096 | 28 | 114,688 | 114,660 | 5,505,024 | 5,390,364 |
| block3 | 4096 | 28 | 114,688 | 114,660 | 5,505,024 | 5,390,364 |
| block4 | 4096 | 28 | 114,688 | 114,660 | 5,505,024 | 5,390,364 |
| block170 | 4096 | 28 | 114,688 | 114,660 | 5,505,024 | 5,390,364 |

## Alpha Scaling

| Batch Size | Alpha | Engine CCF |
|---:|---:|---:|
| 16 | 0.994932 | 1.005094 |
| 64 | 0.994259 | 1.005774 |
| 256 | 0.994086 | 1.005950 |
| 1024 | 0.994042 | 1.005994 |
| 4096 | 0.994031 | 1.006005 |

## Interpretation

Evaluated W[16]/W[17] factorization scaling across 6 real Bitcoin headers and 5 batch sizes (16 to 4096). Total candidate evaluations: 32,736. Alpha scales from 0.994932 at N=16 down to 0.994031 at N=4096. Factorized Engine CCF scales up to 1.006005 at N=4096. Cumulative net ops eliminated: 915,768. Zero schedule reconstruction, state, digest, or predicate mismatches across all batch sizes.
