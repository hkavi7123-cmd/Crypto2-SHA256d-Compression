# STAGE 4 — EXPERIMENT RESULTS TABLES

## Workload: NegativeControl_Uncorrelated

| N | Independent | Cache Construction | Lookup | Apply | Verify | Storage | Residual | Total Cached | CCR | μ | Runtime Baseline | Runtime Cached | Speedup | Exactness | Decision |
| - | ----------: | -----------------: | -----: | ----: | -----: | ------: | -------: | -----------: | --: | -: | ---------------: | -------------: | ------: | --------- | -------- |
|      2 |          20 |                  0 |      0 |     0 |      0 |       0 |       20 |           20 | 1.00 | 1.0000 |         0.000001s |       0.000001s |   1.00x | EXACT     | REJECTED |
|      4 |          40 |                  0 |      0 |     0 |      0 |       0 |       40 |           40 | 1.00 | 1.0000 |         0.000000s |       0.000000s |   1.00x | EXACT     | REJECTED |
|     16 |         160 |                  0 |      0 |     0 |      0 |       0 |      160 |          160 | 1.00 | 1.0000 |         0.000000s |       0.000000s |   1.00x | EXACT     | REJECTED |
|    256 |       2,560 |                  0 |      0 |     0 |      0 |       0 |    2,560 |        2,560 | 1.00 | 1.0000 |         0.000000s |       0.000000s |   1.00x | EXACT     | REJECTED |
|   4096 |      40,960 |                  0 |      0 |     0 |      0 |       0 |   40,960 |       40,960 | 1.00 | 1.0000 |         0.000000s |       0.000000s |   1.00x | EXACT     | REJECTED |


## Workload: PositiveControl_TypeA_Invariant

| N | Independent | Cache Construction | Lookup | Apply | Verify | Storage | Residual | Total Cached | CCR | μ | Runtime Baseline | Runtime Cached | Speedup | Exactness | Decision |
| - | ----------: | -----------------: | -----: | ----: | -----: | ------: | -------: | -----------: | --: | -: | ---------------: | -------------: | ------: | --------- | -------- |
|      2 |          18 |                  8 |      2 |     2 |      2 |       1 |        2 |           15 | 1.20 | 0.8333 |         0.000001s |       0.000023s |   0.02x | EXACT     | ACCEPTED |
|      4 |          36 |                  8 |      4 |     4 |      4 |       1 |        4 |           21 | 1.71 | 0.5833 |         0.000000s |       0.000012s |   0.03x | EXACT     | ACCEPTED |
|     16 |         144 |                  8 |     16 |    16 |     16 |       1 |       16 |           57 | 2.53 | 0.3958 |         0.000000s |       0.000023s |   0.01x | EXACT     | ACCEPTED |
|    256 |       2,304 |                  8 |    256 |   256 |    100 |       1 |      256 |          621 | 3.71 | 0.2695 |         0.000000s |       0.000237s |   0.00x | EXACT     | ACCEPTED |
|   4096 |      36,864 |                  8 |  4,096 | 4,096 |    100 |       1 |    4,096 |        8,301 | 4.44 | 0.2252 |         0.000000s |       0.006522s |   0.00x | EXACT     | ACCEPTED |


## Workload: PositiveControl_TypeB_Delta

| N | Independent | Cache Construction | Lookup | Apply | Verify | Storage | Residual | Total Cached | CCR | μ | Runtime Baseline | Runtime Cached | Speedup | Exactness | Decision |
| - | ----------: | -----------------: | -----: | ----: | -----: | ------: | -------: | -----------: | --: | -: | ---------------: | -------------: | ------: | --------- | -------- |
|      2 |          12 |                  0 |      0 |     0 |      0 |       0 |       12 |           12 | 1.00 | 1.0000 |         0.000001s |       0.000001s |   1.00x | EXACT     | REJECTED |
|      4 |          24 |                  4 |      4 |     8 |      4 |       2 |        8 |           22 | 1.09 | 0.9167 |         0.000000s |       0.000022s |   0.02x | EXACT     | ACCEPTED |
|     16 |          96 |                  4 |     16 |    32 |     16 |       2 |       32 |           70 | 1.37 | 0.7292 |         0.000000s |       0.000021s |   0.01x | EXACT     | ACCEPTED |
|    256 |       1,536 |                  4 |    256 |   512 |    100 |       2 |      512 |          874 | 1.76 | 0.5690 |         0.000000s |       0.000227s |   0.00x | EXACT     | ACCEPTED |
|   4096 |      24,576 |                  4 |  4,096 | 8,192 |    100 |       2 |    8,192 |       12,394 | 1.98 | 0.5043 |         0.000000s |       0.003823s |   0.00x | EXACT     | ACCEPTED |


## Workload: PositiveControl_TypeC_Prefix

| N | Independent | Cache Construction | Lookup | Apply | Verify | Storage | Residual | Total Cached | CCR | μ | Runtime Baseline | Runtime Cached | Speedup | Exactness | Decision |
| - | ----------: | -----------------: | -----: | ----: | -----: | ------: | -------: | -----------: | --: | -: | ---------------: | -------------: | ------: | --------- | -------- |
|      2 |          42 |                 20 |      2 |     2 |      2 |       1 |        2 |           27 | 1.56 | 0.6429 |         0.000001s |       0.000025s |   0.02x | EXACT     | ACCEPTED |
|      4 |          84 |                 20 |      4 |     4 |      4 |       1 |        4 |           33 | 2.55 | 0.3929 |         0.000000s |       0.000011s |   0.02x | EXACT     | ACCEPTED |
|     16 |         336 |                 20 |     16 |    16 |     16 |       1 |       16 |           69 | 4.87 | 0.2054 |         0.000001s |       0.000031s |   0.02x | EXACT     | ACCEPTED |
|    256 |       5,376 |                 20 |    256 |   256 |    100 |       1 |      256 |          633 | 8.49 | 0.1177 |         0.000001s |       0.000261s |   0.00x | EXACT     | ACCEPTED |
|   4096 |      86,016 |                 20 |  4,096 | 4,096 |    100 |       1 |    4,096 |        8,313 | 10.35 | 0.0966 |         0.000001s |       0.005208s |   0.00x | EXACT     | ACCEPTED |


## Workload: PositiveControl_TypeD_Composition

| N | Independent | Cache Construction | Lookup | Apply | Verify | Storage | Residual | Total Cached | CCR | μ | Runtime Baseline | Runtime Cached | Speedup | Exactness | Decision |
| - | ----------: | -----------------: | -----: | ----: | -----: | ------: | -------: | -----------: | --: | -: | ---------------: | -------------: | ------: | --------- | -------- |
|      2 |          10 |                  0 |      0 |     0 |      0 |       0 |       10 |           10 | 1.00 | 1.0000 |         0.000001s |       0.000001s |   1.00x | EXACT     | REJECTED |
|      4 |          20 |                  0 |      0 |     0 |      0 |       0 |       20 |           20 | 1.00 | 1.0000 |         0.000000s |       0.000000s |   1.00x | EXACT     | REJECTED |
|     16 |          80 |                  3 |     16 |    32 |     16 |       2 |       32 |           69 | 1.16 | 0.8625 |         0.000000s |       0.000034s |   0.01x | EXACT     | ACCEPTED |
|    256 |       1,280 |                  3 |    256 |   512 |    100 |       2 |      512 |          873 | 1.47 | 0.6820 |         0.000001s |       0.000265s |   0.00x | EXACT     | ACCEPTED |
|   4096 |      20,480 |                  3 |  4,096 | 8,192 |    100 |       2 |    8,192 |       12,393 | 1.65 | 0.6051 |         0.000001s |       0.003839s |   0.00x | EXACT     | ACCEPTED |


## Workload: PositiveControl_TypeF_Incremental

| N | Independent | Cache Construction | Lookup | Apply | Verify | Storage | Residual | Total Cached | CCR | μ | Runtime Baseline | Runtime Cached | Speedup | Exactness | Decision |
| - | ----------: | -----------------: | -----: | ----: | -----: | ------: | -------: | -----------: | --: | -: | ---------------: | -------------: | ------: | --------- | -------- |
|      2 |         400 |                 20 |      2 |    10 |      2 |       3 |       10 |           37 | 10.81 | 0.0925 |         0.000001s |       0.000038s |   0.01x | EXACT     | ACCEPTED |
|      4 |         800 |                 20 |      4 |    20 |      4 |       3 |       20 |           51 | 15.69 | 0.0638 |         0.000000s |       0.000021s |   0.02x | EXACT     | ACCEPTED |
|     16 |       3,200 |                 20 |     16 |    80 |     16 |       3 |       80 |          135 | 23.70 | 0.0422 |         0.000001s |       0.000047s |   0.01x | EXACT     | ACCEPTED |
|    256 |      51,200 |                 20 |    256 | 1,280 |    100 |       3 |    1,280 |        1,659 | 30.86 | 0.0324 |         0.000000s |       0.000394s |   0.00x | EXACT     | ACCEPTED |
|   4096 |     819,200 |                 20 |  4,096 | 20,480 |    100 |       3 |   20,480 |       24,699 | 33.17 | 0.0302 |         0.000000s |       0.006129s |   0.00x | EXACT     | ACCEPTED |


## Workload: Tier1_NBody_Multipole

| N | Independent | Cache Construction | Lookup | Apply | Verify | Storage | Residual | Total Cached | CCR | μ | Runtime Baseline | Runtime Cached | Speedup | Exactness | Decision |
| - | ----------: | -----------------: | -----: | ----: | -----: | ------: | -------: | -----------: | --: | -: | ---------------: | -------------: | ------: | --------- | -------- |
|      2 |       1,408 |                  0 |      0 |     0 |      0 |       0 |    1,408 |        1,408 | 1.00 | 1.0000 |         0.000000s |       0.000000s |   1.00x | NUMERICALLY_APPROXIMATE | REJECTED |
|      4 |       2,816 |              2,500 |      8 |   140 |      8 |      32 |      140 |        2,688 | 1.05 | 0.9091 |         0.000000s |       0.000019s |   0.01x | NUMERICALLY_APPROXIMATE | ACCEPTED |
|     16 |      11,264 |              2,500 |     32 |   560 |     32 |      32 |      560 |        3,156 | 3.57 | 0.0554 |         0.000000s |       0.000017s |   0.01x | NUMERICALLY_APPROXIMATE | ACCEPTED |
|    256 |     180,224 |              2,500 |    512 | 8,960 |    200 |      32 |    8,960 |       12,204 | 14.77 | 0.0536 |         0.000000s |       0.000218s |   0.00x | NUMERICALLY_APPROXIMATE | ACCEPTED |
|   4096 |   2,883,584 |              2,500 |  8,192 | 143,360 |    200 |      32 |  143,360 |      154,284 | 18.69 | 0.0526 |         0.000000s |       0.003421s |   0.00x | NUMERICALLY_APPROXIMATE | ACCEPTED |
|  65536 |  46,137,344 |              2,500 | 131,072 | 2,293,760 |    200 |      32 | 2,293,760 |    2,427,564 | 19.01 | 0.0526 |         0.000000s |       0.043460s |   0.00x | NUMERICALLY_APPROXIMATE | ACCEPTED |


## Workload: Tier2_FDTD_WaveSweep

| N | Independent | Cache Construction | Lookup | Apply | Verify | Storage | Residual | Total Cached | CCR | μ | Runtime Baseline | Runtime Cached | Speedup | Exactness | Decision |
| - | ----------: | -----------------: | -----: | ----: | -----: | ------: | -------: | -----------: | --: | -: | ---------------: | -------------: | ------: | --------- | -------- |
|      2 |      24,384 |             11,936 |     64 | 2,560 |      4 |     128 |    2,560 |       14,692 | 1.66 | 0.6025 |         0.000000s |       0.000335s |   0.00x | NUMERICALLY_APPROXIMATE | ACCEPTED |
|      4 |      48,768 |             11,936 |    128 | 5,120 |      8 |     128 |    5,120 |       17,320 | 2.82 | 0.1078 |         0.000000s |       0.000677s |   0.00x | NUMERICALLY_APPROXIMATE | ACCEPTED |
|     16 |     195,072 |             11,936 |    512 | 20,480 |     32 |     128 |   20,480 |       33,088 | 5.90 | 0.1078 |         0.000000s |       0.001886s |   0.00x | NUMERICALLY_APPROXIMATE | ACCEPTED |
|    256 |   3,121,152 |             11,936 |  8,192 | 327,680 |    200 |     128 |  327,680 |      348,136 | 8.97 | 0.1077 |         0.000000s |       0.030732s |   0.00x | NUMERICALLY_APPROXIMATE | ACCEPTED |
|   4096 |  49,938,432 |             11,936 | 131,072 | 5,242,880 |    200 |     128 | 5,242,880 |    5,386,216 | 9.27 | 0.1076 |         0.000001s |       1.838658s |   0.00x | NUMERICALLY_APPROXIMATE | ACCEPTED |
|  65536 | 799,014,912 |             11,936 | 2,097,152 | 83,886,080 |    200 |     128 | 83,886,080 |   85,995,496 | 9.29 | 0.1076 |         0.000000s |      24.429164s |   0.00x | NUMERICALLY_APPROXIMATE | ACCEPTED |


## Workload: Tier3_SHA256d_Control

| N | Independent | Cache Construction | Lookup | Apply | Verify | Storage | Residual | Total Cached | CCR | μ | Runtime Baseline | Runtime Cached | Speedup | Exactness | Decision |
| - | ----------: | -----------------: | -----: | ----: | -----: | ------: | -------: | -----------: | --: | -: | ---------------: | -------------: | ------: | --------- | -------- |
|      2 |       6,692 |                  0 |      0 |     0 |      0 |       0 |    6,692 |        6,692 | 1.00 | 1.0000 |         0.000001s |       0.000001s |   1.00x | EXACT     | REJECTED |
|      4 |      13,384 |                  0 |      0 |     0 |      0 |       0 |   13,384 |       13,384 | 1.00 | 1.0000 |         0.000001s |       0.000001s |   1.00x | EXACT     | REJECTED |
|     16 |      53,536 |                  0 |      0 |     0 |      0 |       0 |   53,536 |       53,536 | 1.00 | 1.0000 |         0.000000s |       0.000000s |   1.00x | EXACT     | REJECTED |
|    256 |     856,576 |                  0 |      0 |     0 |      0 |       0 |  856,576 |      856,576 | 1.00 | 1.0000 |         0.000001s |       0.000001s |   1.00x | EXACT     | REJECTED |
|   4096 |  13,705,216 |                  0 |      0 |     0 |      0 |       0 | 13,705,216 |   13,705,216 | 1.00 | 1.0000 |         0.000001s |       0.000001s |   1.00x | EXACT     | REJECTED |
|  65536 | 219,283,456 |                  0 |      0 |     0 |      0 |       0 | 219,283,456 |  219,283,456 | 1.00 | 1.0000 |         0.000000s |       0.000000s |   1.00x | EXACT     | REJECTED |

