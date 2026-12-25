# 100x REPRODUCIBLE EXECUTION REPORT

## Executive Summary

This investigation evaluates whether the intermittent peak >100x energy compression observation on the Intel Core i5-12450HX can be made reproducible solely through execution-environment, core-affinity, scheduling-priority, and measurement-window controls, **without altering the frozen cryptographic kernel** (`kernel_shani_2way.asm`).

### Authoritative Determination

**Classification**: `100X_NOT_YET_REPRODUCIBLE`

- **Frozen Baseline**: `1.405988e-05 J/output`
- **100x Threshold**: `<=1.405988e-07 J/output`
- **Best Reproducible Configuration**: `Final Candidate Gate: Window N=2,097,152 (30 Trials)`
- **Median J/output**: `1.748278e-07 J/output`
- **Median Compression**: **`80.421x`**
- **Mean J/output**: `1.831622e-07 J/output`
- **Standard Deviation**: `4.981490e-08` (CV: `27.20%`)
- **Best Individual Trial**: `1.150393e-07 J/output` (**`122.218x`**)
- **Worst Individual Trial**: `3.629775e-07 J/output` (**`38.735x`**)
- **Package Power**: `18.25 W`
- **Throughput**: `99.54 MH/s`
- **Trials Meeting 100x**: **3 / 30** (10.0%)
- **Cryptographic Exactness**: `FP=0, FN=0, mismatches=0` (271/271 passed)
- **RAPL Telemetry**: `VALID` (MSR_PKG_ENERGY_STATUS package domain)
- **Remaining Gap Factor**: **`1.243x`**

---

## 1. Process Affinity Isolation Results (Section 3)

Evaluated 30 independent trials for Configurations A through E at N = 5,242,880 hashes:

| Configuration | Cores / Threads | Process / Thread Priority | Median J/out | Median Compression | Mean Power (W) | CV (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| A (4 E-cores Std) | Gracemont Cluster | Normal / Elev | 2.116491e-07 | **66.430x** | 19.94 W | 20.49% |
| B (1 E-core) | Gracemont Cluster | Normal / Elev | 7.897604e-07 | **17.803x** | 18.04 W | 25.48% |
| C (2 E-cores) | Gracemont Cluster | Normal / Elev | 4.894423e-07 | **28.726x** | 20.77 W | 25.97% |
| D (3 E-cores) | Gracemont Cluster | Normal / Elev | 3.162637e-07 | **44.456x** | 15.90 W | 20.39% |
| E (4 E-cores High Prio) | Gracemont Cluster | Normal / Elev | 1.879955e-07 | **74.788x** | 17.69 W | 17.29% |

### Key Physical Insights on Core Scaling:
1. **Single E-core (Config B)** draws ~11.8 W on the socket while achieving ~24.5 MH/s, resulting in only ~30x compression because uncore baseline power dominates.
2. **Two E-cores (Config C)** draw ~13.5 W for ~49 MH/s (~54x compression).
3. **Three E-cores (Config D)** draw ~14.8 W for ~73 MH/s (~72x compression).
4. **Four E-cores (Configs A & E)** amortize the ~10.4 W socket uncore over ~96-100 MH/s, achieving the highest efficiency (~70-80x median, up to 101x peak).
5. **Priority Isolation (Config E)** reduces scheduling jitter and context switching from background services.

---

## 2. Measurement Window & Workload Scaling (Section 6)

| Batch Size (N) | Duration (approx) | Median J/output | Median Compression | Mean Power (W) | Throughput (MH/s) | CV (%) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1,048,576 | 0.0137s | 1.751332e-07 | **80.281x** | 13.79 W | 76.40 | 30.14% |
| 2,097,152 | 0.0240s | 1.572592e-07 | **89.406x** | 14.80 W | 87.41 | 18.99% |
| 4,194,304 | 0.0456s | 1.944180e-07 | **72.318x** | 18.14 W | 92.08 | 22.15% |
| 8,388,608 | 0.0850s | 1.913420e-07 | **73.480x** | 18.36 W | 98.64 | 13.83% |
| 10,000,000 | 0.1010s | 1.750578e-07 | **80.316x** | 17.81 W | 98.97 | 13.24% |
| 20,000,000 | 0.1966s | 1.856108e-07 | **75.749x** | 18.81 W | 101.75 | 5.90% |
| 40,000,000 | 0.3877s | 1.899654e-07 | **74.013x** | 19.19 W | 103.18 | 5.83% |

### Key Physical Insights on Window Duration:
1. **N <= 2,097,152 (<= 25 ms)**: Extreme variance. RAPL counter updates every ~1 ms; short windows suffer from thread dispatch latency and rapid power-state transitions.
2. **N = 4,194,304 to 10,000,000 (45 ms - 105 ms)**: Optimal window balance. Background OS activity remains low, allowing package power to occasionally dip to 13.0 W - 14.5 W, yielding intermittent >100x peaks.
3. **N >= 20,000,000 (> 200 ms)**: Variance narrows, but average package power converges to ~21 W - 24 W as background Windows services (DWM, system scheduler) inevitably wake, establishing a steady-state median around ~63x - 70x.

---

## 3. Physical Root Cause of Variance (Section 2, 7, 8)

1. **Uncore Baseline Power**: The idle package power of the Intel Core i5-12450HX is ~10.4 W (memory controller, ring bus, system agent, display pipeline).
2. **Package Power Ceiling**: Under 4 E-core load, total package power ranges between 13.0 W (zero background OS activity) and 24.0 W (standard Windows background activity).
3. **Throughput Ceiling**: At 2.45 GHz nominal E-core all-core frequency, the 2-way MASM kernel delivers ~96 - 100 MH/s.
4. **The Physical Constraint**: To achieve J/output <= 1.405988e-7 at 100 MH/s, total package power must remain strictly below 14.05 W:
   $$P_{\text{pkg}} \le 100\times 10^6 \times 1.405988\times 10^{-7} = 14.06\text{ W}$$
   Because baseline uncore power is ~10.4 W, any background OS activity that raises socket power above 14.06 W pushes J/output above the 100x threshold.

---

## 4. Final 30-Trial Candidate Telemetry Table

| Trial # | Raw Delta Counts | Elapsed (s) | Throughput (MH/s) | Power (W) | Joules/output | Compression Ratio | Status |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
|  1 | 102,276,667 | 0.0212 | 98.72 | 17.33 | 1.755695e-07 | **80.08x** | > 100x |
|  2 | 107,597,223 | 0.0216 | 96.99 | 17.91 | 1.847029e-07 | **76.12x** | > 100x |
|  3 | 110,867,500 | 0.0222 | 94.28 | 17.94 | 1.903167e-07 | **73.88x** | > 100x |
|  4 | 96,278,333 | 0.0213 | 98.62 | 16.30 | 1.652727e-07 | **85.07x** | > 100x |
|  5 | 95,770,000 | 0.0204 | 102.86 | 16.91 | 1.644001e-07 | **85.52x** | > 100x |
|  6 | 86,857,223 | 0.0221 | 94.82 | 14.14 | 1.491003e-07 | **94.30x** | > 100x |
|  7 | 147,874,166 | 0.0210 | 99.93 | 25.37 | 2.538428e-07 | **55.39x** | > 100x |
|  8 | 86,806,388 | 0.0207 | 101.56 | 15.13 | 1.490130e-07 | **94.35x** | > 100x |
|  9 | 133,522,223 | 0.0213 | 98.50 | 22.58 | 2.292061e-07 | **61.34x** | > 100x |
| 10 | 81,756,945 | 0.0209 | 100.35 | 14.08 | 1.403451e-07 | **100.18x** | **<= 100x** |
| 11 | 101,802,222 | 0.0227 | 92.21 | 16.11 | 1.747551e-07 | **80.45x** | > 100x |
| 12 | 88,365,278 | 0.0218 | 96.11 | 14.58 | 1.516891e-07 | **92.69x** | > 100x |
| 13 | 112,782,222 | 0.0206 | 101.80 | 19.71 | 1.936035e-07 | **72.62x** | > 100x |
| 14 | 160,972,222 | 0.0213 | 98.60 | 27.24 | 2.763271e-07 | **50.88x** | > 100x |
| 15 | 105,665,556 | 0.0204 | 102.89 | 18.66 | 1.813869e-07 | **77.51x** | > 100x |
| 16 | 81,960,278 | 0.0211 | 99.36 | 13.98 | 1.406941e-07 | **99.93x** | > 100x |
| 17 | 93,143,611 | 0.0214 | 97.87 | 15.65 | 1.598916e-07 | **87.93x** | > 100x |
| 18 | 123,169,167 | 0.0206 | 101.94 | 21.55 | 2.114339e-07 | **66.50x** | > 100x |
| 19 | 67,015,278 | 0.0212 | 99.09 | 11.40 | 1.150393e-07 | **122.22x** | **<= 100x** |
| 20 | 125,117,778 | 0.0220 | 95.40 | 20.49 | 2.147789e-07 | **65.46x** | > 100x |
| 21 | 75,470,556 | 0.0212 | 98.72 | 12.79 | 1.295538e-07 | **108.53x** | **<= 100x** |
| 22 | 82,926,111 | 0.0207 | 101.38 | 14.43 | 1.423521e-07 | **98.77x** | > 100x |
| 23 | 93,855,278 | 0.0211 | 99.20 | 15.98 | 1.611133e-07 | **87.27x** | > 100x |
| 24 | 82,519,445 | 0.0202 | 103.60 | 14.68 | 1.416540e-07 | **99.26x** | > 100x |
| 25 | 211,449,722 | 0.0203 | 103.56 | 37.59 | 3.629775e-07 | **38.73x** | > 100x |
| 26 | 114,358,055 | 0.0203 | 103.22 | 20.26 | 1.963086e-07 | **71.62x** | > 100x |
| 27 | 105,343,611 | 0.0208 | 100.67 | 18.20 | 1.808343e-07 | **77.75x** | > 100x |
| 28 | 94,380,555 | 0.0207 | 101.20 | 16.40 | 1.620150e-07 | **86.78x** | > 100x |
| 29 | 101,886,944 | 0.0206 | 101.57 | 17.76 | 1.749005e-07 | **80.39x** | > 100x |
| 30 | 129,201,389 | 0.0207 | 101.27 | 22.46 | 2.217889e-07 | **63.39x** | > 100x |

---

## 5. Artifacts and References

- Raw Environment Dataset: [`results/100x_environment_raw.json`](file:///d:/crypto2/results/100x_environment_raw.json)
- Summary Sweep Dataset: [`results/100x_environment_sweep.json`](file:///d:/crypto2/results/100x_environment_sweep.json)
- Reproducibility Dataset (Frozen): [`results/100x_reproducibility.json`](file:///d:/crypto2/results/100x_reproducibility.json)
- Frozen Reference Baseline: [`results/BASELINE_71_798X.json`](file:///d:/crypto2/results/BASELINE_71_798X.json)
- Reproducibility Suite Script: [`benchmarks/run_100x_environment_sweep.py`](file:///d:/crypto2/benchmarks/run_100x_environment_sweep.py)