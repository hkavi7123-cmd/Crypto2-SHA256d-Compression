# Stage 56 Part 2: Message-Schedule Factorization Scaling

- Headers tested: 6
- Batch sizes tested: [16, 64, 256, 1024, 4096]
- Total candidate evaluations: 32,736
- Cumulative net operations eliminated: 914,928
- Asymptotic scaling alpha (N=4096): 0.994031
- Maximum Factorized Engine CCF (N=4096): 1.006005
- Total reconstruction mismatches: 0
- Total state mismatches: 0
- Total digest mismatches: 0
- Total predicate mismatches: 0
- Total False Positives (FP): 0
- Total False Negatives (FN): 0
- Exact: True

## Scaling Metrics by Batch Size

| Batch Size (N) | Total Candidates | Canon Sched Work | Fact Sched Work | Setup Ops | Gross Ops Saved | Net Ops Saved | Canon Baseline Work | Fact Engine Work | Engine CCF | Measured Alpha |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 96 | 129,024 | 126,672 | 168 | 2,520 | 2,352 | 464,112 | 461,760 | 1.005094 | 0.994932 |
| 64 | 384 | 516,096 | 505,680 | 168 | 10,584 | 10,416 | 1,814,256 | 1,803,840 | 1.005774 | 0.994259 |
| 256 | 1,536 | 2,064,384 | 2,021,712 | 168 | 42,840 | 42,672 | 7,214,832 | 7,172,160 | 1.005950 | 0.994086 |
| 1024 | 6,144 | 8,257,536 | 8,085,840 | 168 | 171,864 | 171,696 | 28,817,136 | 28,645,440 | 1.005994 | 0.994042 |
| 4096 | 24,576 | 33,030,144 | 32,342,352 | 168 | 687,960 | 687,792 | 115,226,352 | 114,538,560 | 1.006005 | 0.994031 |

Evaluated W[16]/W[17] factorization scaling across 6 real Bitcoin headers and 5 batch sizes (16 to 4096). Total candidate evaluations: 32,736. Alpha scales from 0.994932 at N=16 down to 0.994031 at N=4096. Factorized Engine CCF scales up to 1.006005 at N=4096. Zero reconstruction, state, digest, or predicate mismatches across all batch sizes.
