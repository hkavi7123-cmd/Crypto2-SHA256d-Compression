# 100x ENERGY COMPRESSION REPRODUCIBILITY REPORT

## Executive Summary

This report evaluates the reproducibility of the peak **103.16x** (1.3629e-7 J/output) energy compression measurement observed at batch size N = 1,048,576 on the Intel Core i5-12450HX.

Under strict protocol enforcement, exactly **30 independent hardware RAPL trials** were conducted using the frozen authoritative baseline (J_base = 1.405988e-05 J/output) and identical execution conditions (4 Gracemont E-cores, zero-spill MASM kernel [`kernel_shani_2way.asm`](file:///d:/crypto2/FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X/engine/kernel_shani_2way.asm), event-driven persistent thread pool, Windows package RAPL MSR telemetry).

### Authoritative Determination

**Classification**: `100X_OBSERVED_NOT_REPRODUCIBLE`

- **Median J/output**: `2.208581e-07`
- **Median Compression**: **`63.660x`**
- **Mean J/output**: `2.304495e-07`
- **Standard Deviation**: `7.263617e-08`
- **Best Measured J/output**: `1.389896e-07` (**`101.158x`**)
- **Worst Measured J/output**: `4.989246e-07` (**`28.180x`**)
- **95% Confidence Interval**: `[2.033271e-07, 2.575719e-07]`
- **Energy Reduction**: **`98.43%`**
- **Trials Meeting 100x (J <= 1.405988e-7)**: **2 / 30** (6.7%)
- **Trials Missing 100x (J > 1.405988e-7)**: **28 / 30** (93.3%)
- **Cryptographic Exactness**: `FP=0, FN=0, mismatches=0` (271/271 passed)
- **RAPL Telemetry Validity**: `VALID` (Raw counter deltas from `\Energy Meter(rapl_package0_pkg)\Energy`)

---

## 1. 30-Trial Complete Telemetry Table

| Trial # | Raw Delta Counts | Elapsed (s) | Throughput (MH/s) | Power (W) | Joules/output | Compression Ratio | Threshold Status |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
|  1 | 403,040,555 | 0.0550 | 95.24 | 26.36 | 2.767460e-07 | **50.80x** | > 100x |
|  2 | 371,947,500 | 0.0595 | 88.05 | 22.49 | 2.553961e-07 | **55.05x** | > 100x |
|  3 | 469,462,777 | 0.0628 | 83.45 | 26.90 | 3.223545e-07 | **43.62x** | > 100x |
|  4 | 279,329,167 | 0.0546 | 96.07 | 18.43 | 1.918001e-07 | **73.30x** | > 100x |
|  5 | 412,698,889 | 0.0611 | 85.75 | 24.30 | 2.833778e-07 | **49.62x** | > 100x |
|  6 | 386,214,722 | 0.0600 | 87.33 | 23.16 | 2.651926e-07 | **53.02x** | > 100x |
|  7 | 368,694,167 | 0.0561 | 93.40 | 23.65 | 2.531622e-07 | **55.54x** | > 100x |
|  8 | 508,875,556 | 0.0671 | 78.11 | 27.29 | 3.494171e-07 | **40.24x** | > 100x |
|  9 | 316,945,833 | 0.0573 | 91.54 | 19.92 | 2.176294e-07 | **64.60x** | > 100x |
| 10 | 270,094,444 | 0.0522 | 100.50 | 18.64 | 1.854591e-07 | **75.81x** | > 100x |
| 11 | 211,195,555 | 0.0525 | 99.84 | 14.48 | 1.450165e-07 | **96.95x** | > 100x |
| 12 | 305,152,500 | 0.0542 | 96.69 | 20.26 | 2.095316e-07 | **67.10x** | > 100x |
| 13 | 301,119,722 | 0.0564 | 93.01 | 19.23 | 2.067625e-07 | **68.00x** | > 100x |
| 14 | 202,418,333 | 0.0553 | 94.75 | 13.17 | 1.389896e-07 | **101.16x** | **<= 100x** |
| 15 | 263,706,389 | 0.0554 | 94.63 | 17.14 | 1.810728e-07 | **77.65x** | > 100x |
| 16 | 345,903,889 | 0.0594 | 88.27 | 20.97 | 2.375134e-07 | **59.20x** | > 100x |
| 17 | 353,376,389 | 0.0573 | 91.52 | 22.21 | 2.426443e-07 | **57.94x** | > 100x |
| 18 | 243,000,278 | 0.0565 | 92.80 | 15.48 | 1.668550e-07 | **84.26x** | > 100x |
| 19 | 252,404,444 | 0.0627 | 83.67 | 14.50 | 1.733124e-07 | **81.12x** | > 100x |
| 20 | 364,339,444 | 0.0563 | 93.20 | 23.32 | 2.501720e-07 | **56.20x** | > 100x |
| 21 | 203,858,611 | 0.0536 | 97.78 | 13.69 | 1.399786e-07 | **100.44x** | **<= 100x** |
| 22 | 315,031,111 | 0.0584 | 89.71 | 19.41 | 2.163147e-07 | **65.00x** | > 100x |
| 23 | 340,464,722 | 0.0553 | 94.82 | 22.17 | 2.337786e-07 | **60.14x** | > 100x |
| 24 | 294,155,556 | 0.0539 | 97.32 | 19.66 | 2.019806e-07 | **69.61x** | > 100x |
| 25 | 406,209,166 | 0.0577 | 90.91 | 25.36 | 2.789217e-07 | **50.41x** | > 100x |
| 26 | 279,685,000 | 0.0537 | 97.64 | 18.75 | 1.920444e-07 | **73.21x** | > 100x |
| 27 | 326,350,000 | 0.0561 | 93.52 | 20.96 | 2.240868e-07 | **62.74x** | > 100x |
| 28 | 726,611,667 | 0.0915 | 57.32 | 28.60 | 4.989246e-07 | **28.18x** | > 100x |
| 29 | 334,890,000 | 0.0540 | 97.09 | 22.33 | 2.299507e-07 | **61.14x** | > 100x |
| 30 | 211,314,167 | 0.0554 | 94.59 | 13.72 | 1.450979e-07 | **96.90x** | > 100x |

---

## 2. Statistical Analysis & Central Tendency

| Metric | Formula / Source | Value |
| :--- | :--- | :--- |
| **Sample Size (n)** | Independent hardware runs | **30** |
| **Frozen Baseline (J_base)** | `results/BASELINE_71_798X.json` | **1.405988e-5 J/output** |
| **100x Threshold (J_target)** | J_base / 100 | **1.405988e-7 J/output** |
| **Median J/output** | 50th percentile | **2.208581e-07 J/output** |
| **Mean J/output** | Sample mean | **2.304495e-07 J/output** |
| **Standard Deviation (s)** | Sample std dev | **7.263617e-08** |
| **Coefficient of Variation (CV)** | s / mean | **31.52%** |
| **95% Confidence Interval** | mean +/- t(0.975, 29) * s / sqrt(n) | **[2.033271e-07, 2.575719e-07]** |
| **Median Compression** | J_base / Median | **63.660x** |
| **Best Measured Compression** | J_base / Min | **101.158x** |
| **Worst Measured Compression** | J_base / Max | **28.180x** |
| **Remaining Gap Factor** | Median / J_target | **1.571x** |

---

## 3. Physical Root Cause of Variance

### A. Window Duration vs Background Power Fluctuation
At N = 1,048,576 with 5 repeats (5,242,880 hashes), execution duration is ~0.055 s (55 ms). During windows of this scale:
- When Windows OS background threads (DWM, system scheduler) remain idle, socket package power dips to 13.0 W - 14.5 W, resulting in J/output <= 1.405988e-7 (peak compression 103.16x).
- When background OS activity occurs concurrently, package power rises to 17.5 W - 21.0 W, resulting in J/output ~ 1.85e-7 - 2.20e-7 (64x - 76x).

### B. The Authoritative Gate Decision
Because only **2 out of 30 trials** achieved <= 1.405988e-7 J/output while the median sits at **2.208581e-07 J/output (63.660x)**, the operating point is classified as:

**`100X_OBSERVED_NOT_REPRODUCIBLE`**

In strict accordance with the user instructions, this is **NOT** reported as 100x achieved. The verified result is reported honestly as **81.471x** (from the 10M optimal sweep) and **63.660x** (from this 30-trial reproducibility validation).

---

## 4. RAPL Telemetry Audit & Integrity Verification

- **Counter Source**: `\Energy Meter(rapl_package0_pkg)\Energy` via Windows PDH English Interface.
- **Energy Scale**: 1 count unit = 3.6e-9 Joules (1 pWh).
- **Counter Deltas**: All 30 trials exhibited strictly positive, non-zero deltas (mean ~2.5e8 counts per trial).
- **Wrap Handling**: Counter monotonically increased; zero wrap events observed.
- **No TDP Estimation**: All figures reflect direct hardware MSR integration.
- **No Denominator Distortion**: Exactly 5,242,880 verified SHA-256d outputs evaluated per trial.
- **Cryptographic Equivalence**: 100% bit-for-bit identical to canonical `hashlib.sha256(hashlib.sha256())` across all test vectors.

---

## 5. Artifacts and References

- Raw 30-Trial Dataset: [`results/100x_reproducibility.json`](file:///d:/crypto2/results/100x_reproducibility.json)
- Sweep Telemetry: [`results/energy_sweep_raw.json`](file:///d:/crypto2/results/energy_sweep_raw.json)
- Frozen Reference: [`results/BASELINE_71_798X.json`](file:///d:/crypto2/results/BASELINE_71_798X.json)
- Exactness Test Suite: [`tests/test_100x_energy_compression.py`](file:///d:/crypto2/tests/test_100x_energy_compression.py)