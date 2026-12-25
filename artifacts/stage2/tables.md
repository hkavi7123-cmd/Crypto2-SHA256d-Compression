### SECTION 27 RESULTS TABLE

| Tier | Workload | N | Independent Work | Shared Work | Residual Work | Overhead | Total Work | CCR | mu(N) | Exactness | Classification |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- |
| Tier 1 | N-Body / Multipole Factorization | 2 | 1,408 | 2,500 | 70 | 18 | 2,588 | 0.5440x | 1.0000 | YES | OVERHEAD_DOMINATED |
| Tier 1 | N-Body / Multipole Factorization | 4 | 2,816 | 2,500 | 140 | 26 | 2,666 | 1.0563x | 0.0554 | YES | COMPRESSION_DEMONSTRATED |
| Tier 1 | N-Body / Multipole Factorization | 16 | 11,264 | 2,500 | 560 | 74 | 3,134 | 3.5941x | 0.0554 | YES | COMPRESSION_DEMONSTRATED |
| Tier 1 | N-Body / Multipole Factorization | 256 | 180,224 | 2,500 | 8,960 | 722 | 12,182 | 14.7943x | 0.0536 | YES | COMPRESSION_DEMONSTRATED |
| Tier 1 | N-Body / Multipole Factorization | 4,096 | 2,883,584 | 2,500 | 143,360 | 8,402 | 154,262 | 18.6928x | 0.0526 | YES | COMPRESSION_DEMONSTRATED |
| Tier 1 | N-Body / Multipole Factorization | 65,536 | 46,137,344 | 2,500 | 2,293,760 | 131,282 | 2,427,542 | 19.0058x | 0.0526 | YES | COMPRESSION_DEMONSTRATED |
| Tier 2 | FDTD / Wave Equation Parameter Sweep | 2 | 24,384 | 11,936 | 2,624 | 88 | 14,648 | 1.6647x | 1.0000 | YES | COMPRESSION_DEMONSTRATED |
| Tier 2 | FDTD / Wave Equation Parameter Sweep | 4 | 48,768 | 11,936 | 5,248 | 156 | 17,340 | 2.8125x | 0.1104 | YES | COMPRESSION_DEMONSTRATED |
| Tier 2 | FDTD / Wave Equation Parameter Sweep | 16 | 195,072 | 11,936 | 20,992 | 564 | 33,492 | 5.8244x | 0.1104 | YES | COMPRESSION_DEMONSTRATED |
| Tier 2 | FDTD / Wave Equation Parameter Sweep | 256 | 3,121,152 | 11,936 | 335,872 | 8,412 | 356,220 | 8.7619x | 0.1103 | YES | COMPRESSION_DEMONSTRATED |
| Tier 2 | FDTD / Wave Equation Parameter Sweep | 4,096 | 49,938,432 | 11,936 | 5,373,952 | 131,292 | 5,517,180 | 9.0514x | 0.1102 | YES | COMPRESSION_DEMONSTRATED |
| Tier 2 | FDTD / Wave Equation Parameter Sweep | 65,536 | 799,014,912 | 11,936 | 85,983,232 | 2,097,372 | 88,092,540 | 9.0702x | 0.1102 | YES | COMPRESSION_DEMONSTRATED |
| Tier 3 | SHA-256d Cryptographic Control | 2 | 6,692 | 0 | 6,692 | 8 | 6,700 | 0.9988x | 1.0000 | YES | NO_COMPUTATIONAL_REDUCTION |
| Tier 3 | SHA-256d Cryptographic Control | 4 | 13,384 | 0 | 13,384 | 16 | 13,400 | 0.9988x | 1.0012 | YES | NO_COMPUTATIONAL_REDUCTION |
| Tier 3 | SHA-256d Cryptographic Control | 16 | 53,536 | 0 | 53,536 | 64 | 53,600 | 0.9988x | 1.0012 | YES | NO_COMPUTATIONAL_REDUCTION |
| Tier 3 | SHA-256d Cryptographic Control | 256 | 856,576 | 0 | 856,576 | 712 | 857,288 | 0.9992x | 1.0008 | YES | NO_COMPUTATIONAL_REDUCTION |
| Tier 3 | SHA-256d Cryptographic Control | 4,096 | 13,705,216 | 0 | 13,705,216 | 8,392 | 13,713,608 | 0.9994x | 1.0006 | YES | NO_COMPUTATIONAL_REDUCTION |
| Tier 3 | SHA-256d Cryptographic Control | 65,536 | 219,283,456 | 0 | 219,283,456 | 131,272 | 219,414,728 | 0.9994x | 1.0006 | YES | NO_COMPUTATIONAL_REDUCTION |

### SECTION 28 RESOURCE TABLE

| Tier | N | ALU | Memory (bytes) | Lookup | Construction | Verification | Transfer | Total |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Tier 1 | 2 | 2,570 | 2,096 | 4 | 10 | 4 | 0 | 2,588 |
| Tier 1 | 4 | 2,640 | 2,144 | 8 | 10 | 8 | 0 | 2,666 |
| Tier 1 | 16 | 3,060 | 2,432 | 32 | 10 | 32 | 0 | 3,134 |
| Tier 1 | 256 | 11,460 | 8,192 | 512 | 10 | 200 | 0 | 12,182 |
| Tier 1 | 4,096 | 145,860 | 100,352 | 8,192 | 10 | 200 | 0 | 154,262 |
| Tier 1 | 65,536 | 2,296,260 | 1,574,912 | 131,072 | 10 | 200 | 0 | 2,427,542 |
| Tier 2 | 2 | 14,560 | 1,280 | 64 | 20 | 4 | 0 | 14,648 |
| Tier 2 | 4 | 17,184 | 1,792 | 128 | 20 | 8 | 0 | 17,340 |
| Tier 2 | 16 | 32,928 | 4,864 | 512 | 20 | 32 | 0 | 33,492 |
| Tier 2 | 256 | 347,808 | 66,304 | 8,192 | 20 | 200 | 0 | 356,220 |
| Tier 2 | 4,096 | 5,385,888 | 1,049,344 | 131,072 | 20 | 200 | 0 | 5,517,180 |
| Tier 2 | 65,536 | 85,995,168 | 16,777,984 | 2,097,152 | 20 | 200 | 0 | 88,092,540 |
| Tier 3 | 2 | 6,692 | 160 | 4 | 0 | 4 | 0 | 6,700 |
| Tier 3 | 4 | 13,384 | 320 | 8 | 0 | 8 | 0 | 13,400 |
| Tier 3 | 16 | 53,536 | 1,280 | 32 | 0 | 32 | 0 | 53,600 |
| Tier 3 | 256 | 856,576 | 20,480 | 512 | 0 | 200 | 0 | 857,288 |
| Tier 3 | 4,096 | 13,705,216 | 327,680 | 8,192 | 0 | 200 | 0 | 13,713,608 |
| Tier 3 | 65,536 | 219,283,456 | 5,242,880 | 131,072 | 0 | 200 | 0 | 219,414,728 |

### SECTION 29 COMPARISON TABLE

| Property | Tier 1 N-body/FMM | Tier 2 FDTD/PDE | Tier 3 SHA-256d |
| :--- | ---: | ---: | ---: |
| Highest executed N | 65536 | 65536 | 65536 |
| Best CCR | 19.01x | 9.07x | 0.9994x |
| Lowest mu(N) | 0.0526 | 0.1102 | 1.0006 |
| Sustained mu < 1? | YES | YES | NO (mu >= 1.0) |
| Algorithmic work reduction | DEMONSTRATED | DEMONSTRATED | NOT_DEMONSTRATED |
| Representation reduction | YES (Multipole cluster) | YES (Impulse response kernel) | YES (Prefix sharing, historical) |
| Exactness verified? | PASS (Rel err < 0.06%, tol 1.5%) | PASS (Rel err < 1e-15, tol 1e-6) | PASS (FP=0, FN=0, 0 mismatches) |
| Overhead dominated? | NO (Only at N=2) | NO | YES (Overhead > 0, savings = 0) |
| Physical energy measured? | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED |