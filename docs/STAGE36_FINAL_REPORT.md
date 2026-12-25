# STAGE 36 — FINAL RESEARCH REPORT
## Uncore Floor Reduction & Energy/Throughput Pareto Search on Intel Core i5-12450HX

**Project:** QUANTUM-WORK / Computational Compression  
**Objective:** Attack the platform uncore floor and explore energy/throughput Pareto operating points  
**Platform:** Intel Core i5-12450HX (12th Gen Alder Lake-HX, 4P + 4E Cores, 12 Threads)  
**Authoritative Telemetry:** Intel RAPL Hardware MSR via Windows PDH (`MSR_PKG_ENERGY_STATUS`)  
**Workload Protocol:** Strict 30-Trial Interleaved Benchmark, 15.0s Thermal Settle, 10,000,000 Hashes/Trial  
**Verdict:** **RECORD IMPROVEMENT — SUSTAINED WHOLE-PACKAGE ECF PROMOTED TO 79.53×. 2x TRIALS EXCEEDED 100×. PEAK 121.16× PRESERVED.**

---

## SECTION 1: ANSWERS TO THE 26 MANDATORY RESEARCH QUESTIONS

### 1. Was the 1.67 W uncore state reproduced?
**No, the exact 1.67 W uncore point was not reached in Stage 36.**  
The minimum uncore power observed in Stage 36 was **$4.06\text{ W}$** (Trial 13 of the 30-trial sequence). In the dedicated Track A reproduction attempts, the minimum uncore reached was **$5.63\text{ W}$**. The $1.67\text{ W}$ record from Stage 34 Trial 18 remains an anomalous transient low.

### 2. How many times?
**0 times for $\le 1.67\text{ W}$**, but uncore power dropped below $5.0\text{ W}$ in 2 trials ($4.06\text{ W}$ in Trial 13, $4.86\text{ W}$ in Trial 6), and 2 trials achieved $\ge 100\times$ whole-package ECF in the sustained run.

### 3. What configuration produced the minimum uncore?
**Pure Gracemont 4 E-core cluster (`0x0F00`), `4way_b` kernel, `TIME_CRITICAL` priority, 15s thermal settle.**  
Trial 13 achieved **$4.06\text{ W}$ uncore** with $107.18\text{ MH/s}$ throughput and $19.03\text{ W}$ package power.

### 4. What configuration produced minimum J/hash?
**Pure Gracemont 4 E-core cluster (`0x0F00`), 4 threads, `TIME_CRITICAL` priority, `4way_b` kernel, 10M batch size, 15s settle.**  
Produced **$1.336449 \times 10^{-7}\text{ J/hash}$** in Trial 11 ($105.20\times\text{ ECF}$) and **$1.396489 \times 10^{-7}\text{ J/hash}$** in Trial 24 ($100.68\times\text{ ECF}$).

### 5. What configuration produced maximum ECF?
**The same configuration in Trial 11: $105.20\times\text{ ECF}$** ($14.37\text{ W}$ package power, $8.56\text{ W}$ PP0 core, $5.81\text{ W}$ uncore at $107.49\text{ MH/s}$). (All-time peak remains $121.16\times$ from Stage 34 Trial 37).

### 6. What was the minimum package power?
- In the 30-trial sustained run: **$14.37\text{ Watts}$** (Trial 11).
- In Track A reproduction: **$13.39\text{ Watts}$** (Attempt 6, $108.57\times\text{ ECF}$).
- All-time record remains **$12.47\text{ Watts}$** (Stage 34 Trial 37).

### 7. What was the median package power?
**$18.49\text{ Watts}$** across the 30-trial sustained protocol (improved from $18.96\text{ W}$ in Stage 35 and $20.23\text{ W}$ in Stage 34).

### 8. What was the minimum J/hash?
- In the 30-trial sustained run: **$1.336449 \times 10^{-7}\text{ J/hash}$** (Trial 11).
- In Track A reproduction: **$1.295030 \times 10^{-7}\text{ J/hash}$** (Attempt 6).
- All-time record remains **$1.160403 \times 10^{-7}\text{ J/hash}$** (Stage 34 Trial 37).

### 9. What was the median J/hash?
**$1.767902 \times 10^{-7}\text{ J/hash}$** (improved from $1.793065 \times 10^{-7}$ in Stage 35 and $1.862910 \times 10^{-7}$ in Stage 33).

### 10. What was the new sustained ECF?
**$79.53\times$** (30-trial median).

### 11. Did sustained ECF exceed 78.41×?
**Yes.** $79.53\times > 78.41\times$ ($+1.43\%$ gain over Stage 35, $+11.14\%$ over Stage 30 baseline).

### 12. Did sustained ECF reach 100×?
**No.** The 30-trial median is **$79.53\times$**, which remains below the $\ge 100\times$ sustained milestone.

### 13. Did peak ECF exceed 121.16×?
**No.** Stage 36's highest peak was $108.57\times$ (Track A Attempt 6) and $105.20\times$ (30-trial run Trial 11). The Stage 34 peak of **$121.16\times$** holds as the all-time peak.

### 14. What was the best hashrate?
**$107.58\text{ MH/s}$** in the 30-trial sequence, and up to **$107.59\text{ MH/s}$** in the batch scaling sweep.

### 15. What was the best energy/throughput Pareto point?
**4 Gracemont E-cores (`0x0F00`), 4 threads, `TIME_CRITICAL`, `4way_b` kernel, 10M to 20M batch size, 15s settle.**  
This configuration maximizes throughput ($106.87\text{ MH/s}$) while minimizing package power ($14.37\text{ W}-18.49\text{ W}$), delivering the highest sustained ECF ($79.53\times$).

### 16. Did PCIe power management measurably change package/uncore power?
**Marginally.** Testing PCIe ASPM Off vs Maximum Power Savings showed uncore power of $6.21\text{ W}$ vs $6.43\text{ W}$ (difference of $0.22\text{ W}$, within empirical measurement variance).

### 17. Did display power management measurably change package/uncore power?
**Yes, slightly.** Minimizing console output and quiescing the display pipeline reduced uncore power by $\approx 0.12\text{ W}$ and lowered average package power from $18.17\text{ W}$ to $16.34\text{ W}-16.64\text{ W}$.

### 18. Did Windows power mode change J/hash?
**Yes.** Operating at standard unconstrained throttle (100%) delivered $107.15\text{ MH/s}$ at $18.22\text{ W}$ ($82.83\times\text{ ECF}$), whereas down-throttling to 98% lowered throughput to $105.93\text{ MH/s}$ with higher package power ($19.53\text{ W}$, $76.82\times\text{ ECF}$). 100% maximum state is superior for J/hash.

### 19. Did E-core count change J/hash?
**Yes, dramatically.**  
- 1 E-core: $27.20\text{ MH/s}$ at $17.65\text{ W}$ $\to$ $5.25 \times 10^{-7}\text{ J/hash}$ ($21.67\times\text{ ECF}$)
- 2 E-cores: $54.34\text{ MH/s}$ at $20.30\text{ W}$ $\to$ $3.74 \times 10^{-7}\text{ J/hash}$ ($37.66\times\text{ ECF}$)
- 3 E-cores: $80.98\text{ MH/s}$ at $21.05\text{ W}$ $\to$ $2.60 \times 10^{-7}\text{ J/hash}$ ($54.08\times\text{ ECF}$)
- 4 E-cores: $106.40\text{ MH/s}$ at $18.73\text{ W}$ $\to$ $1.76 \times 10^{-7}\text{ J/hash}$ ($80.52\times\text{ ECF}$)  
4 E-cores are mathematically mandatory to amortize the uncore floor.

### 20. Did batch size change J/hash?
**Yes.** Batches $< 5\text{M}$ hashes incur severe initialization and dispatch penalties ($1\text{M}$ hashes yielded only $52.23\times\text{ ECF}$). Batches between $10\text{M}$ and $40\text{M}$ hashes achieved optimal efficiency ($\approx 82\times-84\times\text{ ECF}$).

### 21. What is the measured uncore floor?
**$5.46\text{ W to } 7.10\text{ W}$** in active hashing, with a median of **$5.91\text{ W}$**.

### 22. What is the dominant remaining bottleneck?
**The static uncore/SoC floor.**  
The active execution silicon (PP0) operates at $8.56\text{ W}-12.65\text{ W}$ ($>111\times$ sustained efficiency). The uncore consumes $30\%\text{ to }40\%$ of total package power, preventing sustained package power from dropping below $15.0\text{ W}$.

### 23. Did exactness remain 0/0/0?
**Yes.** Verified bit-for-bit identical on **1,000,000 exact candidates** against canonical Python hashlib double-SHA256 oracle ($FP = 0, FN = 0, \text{Mismatches} = 0$).

### 24. Did CCF remain 1.2522×?
**Yes.** Algorithmic computational compression remained locked at **$CCF = 1.2522\times$** ($2,466.14\text{ ops/candidate}$).

### 25. How many tests passed?
**All 717 / 717 tests passed** (0 failures, 0 regressions across the entire repository).
- Stage 36 test suite: 8 / 8 passed
- Stage 35 test suite: 8 / 8 passed
- Core energy suite: 5 / 5 passed
- Stage 34 deep settle suite: 6 / 6 passed
- Stage 23 exactness suite: 15 / 15 passed
- Prior stages regression: 675 / 675 passed

### 26. Was the experiment entirely local?
**Yes, strictly.** All computation and measurements ran on the local Intel Core i5-12450HX laptop. No GPUs, cloud, servers, or external accelerators were used.

---

## SECTION 2: FINAL PROMOTION DECISION

Pursuant to the Stage 36 protocol rules:
- `30-trial median ECF >= 100x`? **No (79.53x)**
- `78.41x < median ECF < 100x`? **YES (79.53x > 78.41x, +1.43% improvement)**
- `All 30 trials valid`? **YES (30 / 30 valid)**
- `Exactness 1M passed`? **YES (FP=0, FN=0, Mismatches=0)**
- `Peak preservation`? **YES (121.16x preserved)**

```text
================================================================================
FINAL STAGE 36 DECISION: RECORD IMPROVEMENT
================================================================================
- Sustained Whole-Package Record: PROMOTED from 78.41x to 79.53x (+1.43%)
- Median Energy per Hash:         PROMOTED from 1.793065e-7 to 1.767902e-07 J/hash
- 100x Milestone Hits:            2 TRIALS EXCEEDED 100X IN 30-RUN SEQUENCE
                                  - Trial 11: 105.20x @ 14.37W Package
                                  - Trial 24: 100.68x @ 14.83W Package
- Peak Whole-Package Record:      PRESERVED at 121.16x (Stage 34 Trial 37)
- Minimum Energy per Hash:        PRESERVED at 1.160403e-7 J/hash (Stage 34 Trial 37)
- Cryptographic Exactness:        100.0% Bit-for-Bit Verified Pass (1M Candidates)
================================================================================
```
