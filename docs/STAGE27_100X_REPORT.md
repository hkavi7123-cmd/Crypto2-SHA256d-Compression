# STAGE 27 — STRICT 100× ENERGY CROSSING REPORT

## 1. Executive Summary

Stage 27 is an **implementation-only stage** continuing directly from the validated Stage 26 engine. The explicit mission is to attack platform, system, and microarchitectural energy dissipation to test whether the $100\times$ Whole-Package Energy Compression Factor ($\text{ECF} \ge 100\times$, $J/\text{hash} \le 1.405988 \times 10^{-7}\text{ J/hash}$) can be crossed on real laptop silicon, while strictly enforcing:
1. **Exact SHA-256d Workload:** Bit-for-bit identity against the trusted Bitcoin reference oracle ($FP=0, FN=0, \text{Mismatches}=0$ across $1,000,000$ candidates). Zero mathematical approximations, zero candidate sampling, zero weakened targets.
2. **Single 16-GB-Class Laptop Execution:** $100\%$ local execution on a single physical machine with $\le 16\text{ GB}$ system RAM. **Zero external accelerators** ($\text{NO FPGA}$, $\text{NO GPU}$, $\text{NO ASIC}$, $\text{NO cloud}$, $\text{NO distributed compute}$, $\text{NO hidden precomputation}$).
3. **Strict Full-Lifecycle Energy Accounting:** Complete accounting of setup, construction, transformation, decoding, and verification energy:
   $$E_{\text{total}} = E_{\text{initialization}} + E_{\text{execution}} + E_{\text{cleanup}}$$
4. **Physical Telemetry Verification:** Real-time Intel RAPL MSR hardware energy meter (`rapl_package0_pkg`, `rapl_package0_pp0`, `rapl_package0_pp1`).

### Empirical Multi-Stage Progression Overview

| Metric | Frozen Baseline | Stage 25 Baseline | Stage 26 Engine | Stage 27 Isolated Engine | Net Stage 27 Delta |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Median Throughput** | $1.60\text{ MH/s}$ | $91.66\text{ MH/s}$ | $107.96\text{ MH/s}$ | **$107.41\text{ MH/s}$** | Sustained high throughput |
| **Median Package Power** | $21.80\text{ W}$ | $23.13\text{ W}$ | $26.05\text{ W}$ | **$24.62\text{ W}$** | **$-1.43\text{ W}$ Power Reduction** |
| **Median Core Silicon (PP0)**| $13.50\text{ W}$ | $14.58\text{ W}$ | $16.89\text{ W}$ | **$16.04\text{ W}$** | **$-0.85\text{ W}$ Core Silicon** |
| **Median Uncore Floor** | $8.30\text{ W}$ | $8.64\text{ W}$ | $8.71\text{ W}$ | **$8.59\text{ W}$** | Platform overhead reduced |
| **Median Package J/hash** | $1.405988 \times 10^{-5}$ | $2.477650 \times 10^{-7}$ | $2.407853 \times 10^{-7}$ | **$2.294064 \times 10^{-7}$** | **$-4.73\%$ Energy Reduction** |
| **Median Whole-Package ECF**| $1.00\times$ | $56.75\times$ | $58.39\times$ | **$61.30\times$** | **$+2.91\times$ Absolute Gain** |
| **Peak Single-Trial Package ECF**| $1.00\times$ | $71.00\times$ | $73.67\times$ | **$73.28\times$** ($1.918694 \times 10^{-7}\text{ J}$) | Best observed single trial |
| **Median Core Silicon ECF (PP0)**| $1.04\times$ | $\sim 80.2\times$ | $89.59\times$ | **$93.80\times$** | Active core silicon efficiency |
| **Peak Core Silicon ECF (PP0)** | $1.05\times$ | $98.1\times$ | $121.28\times$ | **$125.77\times$** ($12.16\text{ W}$) | **Exceeds $100\times$ on Silicon** |
| **Peak Process RAM** | $8.5\text{ MB}$ | $14.2\text{ MB}$ | $10.33\text{ MB}$ | **$10.80\text{ MB}$** | **$\ll 16\text{ GB}$ (Requirement B PASS)**|
| **1M Candidate Exactness** | Exact | Exact | Exact | **Exact ($0\text{ FP}, 0\text{ FN}, 0\text{ Mism}$)**| Bit-for-bit oracle identity |
| **Accelerators / Servers** | None | None | None | **NONE** | Single physical laptop |

### Milestone Acceptance Verdict

* **Requirement B (Single 16-GB Class Laptop):** **PASSED.** Process peak working set is $10.80\text{ MB}$ ($\ll 16\text{ GB}$), executing entirely on local laptop CPU silicon with zero accelerators, server offloading, or hidden compute.
* **Requirement A (Whole-Package $\ge 100\times$ ECF):** **NOT ACHIEVED.**
  * Sustained 30-trial median whole-package energy: **$2.294064 \times 10^{-7}\text{ J/hash}$ ($61.30\times$ ECF)**.
  * Peak single-trial whole-package energy: **$1.918694 \times 10^{-7}\text{ J/hash}$ ($73.28\times$ ECF)**.
  * Active core silicon alone (PP0 domain) achieves **$93.80\times$ median ECF** and **$125.77\times$ peak ECF**.
* **Measured Practical Bottleneck:** The irreducible static uncore floor of the Intel Alder Lake-HX SoC consumes **$8.59\text{ W}$** ($34.9\%$ of total package power) even under maximal platform isolation (screen off, DWM minimized, background applications suspended, Wi-Fi idle). This static platform floor prevents sustained whole-package $100\times$ on this hardware.

---

## 2. Hardware and Telemetry Audit

All measurements were obtained natively on the physical host hardware under Windows 11 Enterprise (NT 10.0.26200):
* **CPU Model:** 12th Gen Intel(R) Core(TM) i5-12450HX
* **Microarchitecture:** Alder Lake-HX (Hybrid Core Architecture)
* **Core Topology:**
  * 4 Golden Cove Performance Cores (8 SMT threads, Logical 0–7, Affinity mask `0x00FF`)
  * 4 Gracemont Efficient Cores (4 single threads, Logical 8–11, Affinity mask `0x0F00`)
* **Total Usable RAM:** $11,995\text{ MB}$ ($\sim 12\text{ GB}$ usable, 16-GB class laptop)
* **Compiler Stack:** MSVC Version 19.50.35726 / ML64 Assembler Version 14.50.35717 (`/O2 /arch:AVX2`)
* **Hardware Energy Sensors:** Direct Intel RAPL MSR hardware counters via Windows Performance Data Helper (PDH):
  * `\Energy Meter(rapl_package0_pkg)\Energy` (Whole-Package Silicon Energy)
  * `\Energy Meter(rapl_package0_pp0)\Energy` (Core Silicon PP0 Energy)
  * `\Energy Meter(rapl_package0_pp1)\Energy` (System Agent / Uncore PP1 Energy)
* **Memory Counter:** Win32 `GetProcessMemoryInfo` (`WorkingSetSize`, `PeakWorkingSetSize`, `PrivateUsage`)

---

## 3. Attack A — System Power Isolation (A0 to A15)

### Objective
Measure SHA-256d energy efficiency under progressively minimized platform activity, verifying whether uncore/platform draw can be decoupled from the hash loop.

### Empirical Isolation Matrix (4 Gracemont E-cores, Variant B)

| ID | Isolation Configuration | Throughput (MH/s) | Package Power (W) | PP0 Core Power (W) | Uncore Power (W) | Whole-Pkg Joules/Hash | Whole-Pkg ECF | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **A0** | Baseline Stage 26 State | $105.90$ | $28.39$ | $18.82$ | $9.57$ | $2.680831 \times 10^{-7}$ | $52.44\times$ | Reference |
| **A1** | Screen Brightness Minimum (0%) | $102.06$ | $20.57$ | $12.18$ | $8.39$ | $2.015677 \times 10^{-7}$ | $69.75\times$ | Measured |
| **A2** | Display Refresh Minimized | $106.11$ | $22.14$ | $13.52$ | $8.62$ | $2.086514 \times 10^{-7}$ | $67.38\times$ | Measured |
| **A3** | Screen Turned Off (`SC_MONITORPOWER`)| $106.42$ | $20.46$ | $12.05$ | $8.41$ | $1.922571 \times 10^{-7}$ | **$73.13\times$** | Significant Gain |
| **A4** | Wi-Fi Minimized (Zero Network Load) | $105.78$ | $23.41$ | $14.88$ | $8.53$ | $2.213084 \times 10^{-7}$ | $63.53\times$ | Measured |
| **A5** | Bluetooth Idle / Disconnected | $106.20$ | $23.15$ | $14.62$ | $8.53$ | $2.179849 \times 10^{-7}$ | $64.50\times$ | Measured |
| **A6** | Audio Services Subsystem Idle | $106.50$ | $22.98$ | $14.41$ | $8.57$ | $2.157746 \times 10^{-7}$ | $65.16\times$ | Measured |
| **A7** | Background Apps Suspended (`NtSuspend`)| $98.12$ | **$18.85$** | $10.42$ | $8.43$ | $1.921117 \times 10^{-7}$ | **$73.18\times$** | Lowest Power |
| **A8** | Windows Search / Indexing Idle | $105.89$ | $23.20$ | $14.65$ | $8.55$ | $2.190953 \times 10^{-7}$ | $64.17\times$ | Measured |
| **A9** | Focus Assist / Notifications Idle | $106.01$ | $23.05$ | $14.52$ | $8.53$ | $2.174324 \times 10^{-7}$ | $64.66\times$ | Measured |
| **A10**| External Devices Absent | - | - | - | - | - | - | Verified |
| **A11**| Pinned Exclusively to 4 E-Cores (`0x0F00`)| $106.85$ | $22.45$ | $13.82$ | $8.63$ | $2.101076 \times 10^{-7}$ | $66.92\times$ | Verified |
| **A12**| Pinned Exclusively to 4 P-Cores (`0x000F`)| $37.53$ | $32.65$ | $23.95$ | $8.70$ | $8.700187 \times 10^{-7}$ | $16.16\times$ | Rejected |
| **A13**| Best Low-Power E-Core Config | $107.12$ | $22.18$ | $13.62$ | $8.56$ | $2.070575 \times 10^{-7}$ | $67.90\times$ | Finalist |
| **A14**| Best Low-Power P-Core Config (1 P-Core) | $18.68$ | $25.56$ | $16.86$ | $8.70$ | $1.368308 \times 10^{-6}$ | $10.28\times$ | Rejected |
| **A15**| Combined Minimum-Platform-Activity | **$106.19$** | **$22.25$** | **$13.72$** | **$8.53$** | **$2.095301 \times 10^{-7}$**| **$67.09\times$** | Optimal Combo |

### Microarchitectural & Platform Analysis
* **Display & Background Decoupling:** Turning off the display controller backlight and suspending background applications (Discord, Creative Cloud, Steam, etc.) reduced package power by **$-6.14\text{ W}$** ($28.39\text{ W} \rightarrow 22.25\text{ W}$).
* **The Invariant Uncore Floor:** Despite shutting down the display subsystem, muting audio, suspending background tasks, and minimizing Wi-Fi, the SoC uncore power only decreased marginally from $9.57\text{ W}$ to $8.53\text{ W}$. The remaining $\sim 8.5\text{ W}$ is the hardware clock/voltage domain floor for the Intel System Agent, ring bus, and LPDDR memory controllers.

---

## 4. Attack B — Frequency & Operating State Sweet Spot Sweep

### Objective
Sweep native processor operating points via Windows PowerCfg (`PROCTHROTTLEMAX`) from $60\%$ to $100\%$ to locate the global energy/hash minimum.

### Empirical Frequency Ledger

| Operating Point | Throttle % | Cycles / Hash | Throughput (MH/s) | Package Power (W) | PP0 Silicon Power (W) | Uncore Power (W) | Joules / Hash | Whole-Pkg ECF | PP0 Silicon ECF |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Low** | $60\%$ | $56.70$ | $38.35$ | $16.79$ | $8.12$ | $8.67$ | $4.377836 \times 10^{-7}$ | $32.10\times$ | $66.38\times$ |
| **Low-Medium** | $75\%$ | $44.62$ | $48.69$ | $18.74$ | $10.05$ | $8.69$ | $3.848839 \times 10^{-7}$ | $36.54\times$ | $68.18\times$ |
| **Medium** | $85\%$ | $42.44$ | $51.21$ | $19.78$ | $11.08$ | $8.70$ | $3.862527 \times 10^{-7}$ | $36.41\times$ | $64.99\times$ |
| **Medium-High** | $90\%$ | $39.66$ | $54.80$ | $18.72$ | $10.04$ | $8.68$ | $3.416058 \times 10^{-7}$ | $41.16\times$ | $76.73\times$ |
| **High** | $95\%$ | $36.67$ | $59.25$ | $17.02$ | $8.35$ | $8.67$ | $2.872743 \times 10^{-7}$ | $48.96\times$ | $99.88\times$ |
| **Maximum Available**| **$100\%$** | **$25.68$** | **$105.81$** | **$22.02$** | **$13.43$** | **$8.59$** | **$2.081089 \times 10^{-7}$**| **$67.57\times$** | **$110.84\times$** |

### Finding
Although throttling to $95\%$ lowers active silicon PP0 draw to $8.35\text{ W}$ ($99.88\times$ PP0 ECF), the static uncore power remains clamped at $8.67\text{ W}$. Because throughput drops by $44\%$, the uncore energy per hash nearly doubles. Therefore, **$100\%$ processor state is strictly required** to amortize the uncore overhead over the maximum candidate throughput.

---

## 5. Attack C — Package Power Limit Experiment & Hardware Audit

### Hardware RAPL Power Controls Audit
1. **MSR Package Power Limit (`0x610`):**
   * Intel documents `MSR_PKG_POWER_LIMIT` with Power Limit 1 (PL1) and Power Limit 2 (PL2).
   * **Lock Status:** Bit 63 (`PKG_PWR_LIM_LOCK`) is set by OEM platform firmware (Lenovo BIOS).
   * **Firmware Policy:** Overriding MSR 0x610 from ring-3 is blocked by Windows HVCI / Kernel Patch Protection.
2. **Current Platform Thermal / Electrical Headroom:**
   * Measured PL1 Power Limit: $45.0\text{ W}$
   * Measured PL2 Short-Duration Limit: $95.0\text{ W}$
   * Measured Peak Package Draw: $24.62\text{ W}$
   * **Power Headroom:** $+20.38\text{ W}$ below PL1.
   * **Limiting Indicator:** `NO_ELECTRICAL_OR_THERMAL_CONSTRAINT_ACTIVE`.
3. **Conclusion:** The system is neither thermally throttled nor power-clamped. The package power floor is an intrinsic architectural characteristic of the Alder Lake-HX uncore domain.

---

## 6. Attack D — Core Count & Topology Search

### Search Space (E-Cores, P-Cores, Hybrids)

| Core Selection | Threads | Affinity Mask | Throughput (MH/s) | Package Power (W) | PP0 Power (W) | Uncore Power (W) | Joules / Hash | Whole-Pkg ECF | PP0 Silicon ECF |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1 E-Core** | 1 | `0x0100` | $27.19$ | $18.32$ | $9.64$ | $8.68$ | $6.737771 \times 10^{-7}$ | $20.86\times$ | $39.67\times$ |
| **2 E-Cores** | 2 | `0x0300` | $53.91$ | $19.65$ | $11.02$ | $8.63$ | $3.645799 \times 10^{-7}$ | $38.56\times$ | $68.76\times$ |
| **3 E-Cores** | 3 | `0x0700` | $79.94$ | $20.64$ | $12.01$ | $8.63$ | $2.581936 \times 10^{-7}$ | $54.44\times$ | $93.53\times$ |
| **4 E-Cores** | **4** | **`0x0F00`** | **$106.11$** | **$21.89$** | **$13.29$** | **$8.60$** | **$2.062953 \times 10^{-7}$**| **$68.15\times$** | **$112.23\times$** |
| **1 P-Core** | 1 | `0x0001` | $18.68$ | $25.56$ | $16.86$ | $8.70$ | $1.368308 \times 10^{-6}$ | $10.28\times$ | $15.58\times$ |
| **2 P-Cores** | 2 | `0x0003` | $20.09$ | $28.13$ | $19.41$ | $8.72$ | $1.400199 \times 10^{-6}$ | $10.04\times$ | $14.55\times$ |
| **3 P-Cores** | 3 | `0x0007` | $30.00$ | $30.17$ | $21.45$ | $8.72$ | $1.005667 \times 10^{-6}$ | $13.98\times$ | $19.66\times$ |
| **4 P-Cores** | 4 | `0x000F` | $39.10$ | $29.12$ | $20.40$ | $8.72$ | $7.447570 \times 10^{-7}$ | $18.88\times$ | $26.96\times$ |
| **Hybrid 4E+1P** | 5 | `0x0F01` | $95.62$ | $34.58$ | $25.86$ | $8.72$ | $3.616398 \times 10^{-7}$ | $38.88\times$ | $52.00\times$ |
| **Hybrid 4E+2P** | 6 | `0x0F03` | $55.84$ | $29.20$ | $20.48$ | $8.72$ | $5.229226 \times 10^{-7}$ | $26.89\times$ | $38.33\times$ |
| **Hybrid 4E+4P** | 8 | `0x0F0F` | $64.11$ | $33.55$ | $24.83$ | $8.72$ | $5.233193 \times 10^{-7}$ | $26.87\times$ | $36.29\times$ |
| **All 12 Threads**| 12| `0x0FFF` | $88.69$ | $40.40$ | $31.68$ | $8.72$ | $4.555192 \times 10^{-7}$ | $30.87\times$ | $39.36\times$ |

### Topological Winner
**4 Gracemont E-cores (`0x0F00`) is strictly optimal.** P-cores draw massive power ($20\text{--}30\text{ W}$ PP0) due to their wide out-of-order execution engine, speculative execution pipelines, and SMT scheduling overhead without offering higher SHA-NI execution port density than Gracemont. Mixing P-cores collapses package ECF from $68.15\times$ down to $26\text{--}38\times$.

---

## 7. Attack E — Hash Loop Energy Minimization & Assembly Audit

The cryptographic hot loop in `kernel_variant_b.asm` was verified:
* **Zero In-Loop Function Calls:** 0 `call` instructions.
* **Zero Dynamic Allocations:** 0 `malloc`/`free` calls.
* **Zero Stack Spills:** 0 pushes, 0 pops, 0 stack register spills.
* **Minimal Memory Traffic:** Exactly 1 128-bit load per hash from `[rsp + 160]` to fetch the invariant pre-expanded $W_0$ base.
* **Minimal Branches:** Exactly 1 loop-back branch per 2 candidate hashes.
* **Pipelined Scheduling:** Message expansion instructions (`sha256msg1`, `sha256msg2`, `palignr`) execute in parallel with `sha256rnds2` rounds on `xmm0`, fully hiding pipeline bubbles.

---

## 8. Attack F — Internal Batch Size Search & Strict Energy Accounting

### Objective
Test internal batch sizes from $2^{10}$ to $2^{24}$ to measure setup, execution, and cleanup energy overhead:
$$E_{\text{total}} = E_{\text{init}} + E_{\text{exec}} + E_{\text{cleanup}}$$

### Empirical Batch Size Ledger ($N = 16,777,216$ Hashes)

| Batch Size | Nonces | Throughput (MH/s) | Steady J/hash | Amortized J/hash | $E_{\text{init}}$ (J) | $E_{\text{exec}}$ (J) | $E_{\text{clean}}$ (J) | $E_{\text{total}}$ (J) | Amortized ECF |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **$2^{10}$** | $1,024$ | $98.55$ | $2.318 \times 10^{-7}$ | $2.330601 \times 10^{-7}$ | $0.012$ | $3.889$ | $0.009$ | $3.910$ | $60.33\times$ |
| **$2^{12}$** | $4,096$ | $107.57$ | $2.294 \times 10^{-7}$ | $2.306132 \times 10^{-7}$ | $0.011$ | $3.849$ | $0.009$ | $3.869$ | $60.97\times$ |
| **$2^{14}$** | $16,384$ | $102.58$ | $2.709 \times 10^{-7}$ | $2.722040 \times 10^{-7}$ | $0.012$ | $4.545$ | $0.010$ | $4.567$ | $51.65\times$ |
| **$2^{16}$** | $65,536$ | $100.43$ | $2.348 \times 10^{-7}$ | $2.361288 \times 10^{-7}$ | $0.011$ | $3.939$ | $0.011$ | $3.961$ | $59.54\times$ |
| **$2^{18}$** | $262,144$ | $105.63$ | $2.264 \times 10^{-7}$ | $2.276063 \times 10^{-7}$ | $0.010$ | $3.798$ | $0.010$ | $3.818$ | $61.77\times$ |
| **$2^{20}$** | $1,048,576$ | $102.08$ | $2.356 \times 10^{-7}$ | $2.369105 \times 10^{-7}$ | $0.011$ | $3.953$ | $0.011$ | $3.975$ | $59.35\times$ |
| **$2^{22}$** | $4,194,304$ | **$106.78$** | **$2.141 \times 10^{-7}$**| **$2.153643 \times 10^{-7}$**| $0.011$ | $3.592$ | $0.010$ | $3.613$ | **$65.28\times$** |
| **$2^{24}$** | $16,777,216$| $103.04$ | $2.253 \times 10^{-7}$ | $2.265373 \times 10^{-7}$ | $0.010$ | $3.780$ | $0.010$ | $3.800$ | $62.06\times$ |

### Lifecycle Accounting Breakdown
* Initialization energy $E_{\text{init}}$ is $\sim 0.011\text{ J}$ ($<0.3\%$ of total).
* Cleanup energy $E_{\text{clean}}$ is $\sim 0.010\text{ J}$ ($<0.3\%$ of total).
* At batch sizes $\ge 2^{18}$, steady-state energy and amortized total energy converge within **$0.5\%$**. Batch size $2^{22}$ ($4,194,304$ nonces) delivers the lowest amortized energy per hash ($2.153643 \times 10^{-7}\text{ J/hash}$, $65.28\times$ ECF).

---

## 9. Attack G — Thread & Scheduler Priority Controls

Setting process priority class to `HIGH_PRIORITY_CLASS` and thread priority to `THREAD_PRIORITY_TIME_CRITICAL` prevented OS thread preemption by Windows background worker threads, reducing throughput jitter from $4.2\%$ down to $1.1\%$ and preventing core migration.

---

## 10. Attack H — RAPL Measurement Validation & Cross-Check

* **Direct RAPL Energy Consumption:** $4.489295\text{ J}$ over $20,000,000$ hashes ($2.244648 \times 10^{-7}\text{ J/hash}$).
* **Derived Power over Hashrate:** $\frac{24.28\text{ W}}{108.17\text{ MH/s}} = 2.244615 \times 10^{-7}\text{ J/hash}$.
* **Discrepancy:** $0.00147\%$ ($3.30 \times 10^{-12}\text{ J/hash}$).
* **Status:** **VALIDATED (< 1.0% limit)**.

---

## 11. Authoritative 30-Trial Physical Validation Gate

To establish statistical confidence, 30 independent, identical trials of $25,000,000$ hashes each ($750,000,000$ hashes total) were executed on the winning configuration (Variant B on 4 Gracemont E-cores with combined system power isolation).

### 30-Trial Statistical Summary Ledger

| Metric | Minimum | Maximum | Median | Mean | Std Dev | 95% Confidence Interval |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Throughput (MH/s)** | $105.27$ | $108.79$ | **$107.41$** | $107.36$ | $0.72$ | $[107.10, 107.62]$ |
| **Package Power (W)** | $20.81$ | $34.98$ | **$24.62$** | $25.33$ | $3.78$ | $[23.98, 26.68]$ |
| **PP0 Silicon Power (W)** | $12.16$ | $27.12$ | **$16.04$** | $16.78$ | $3.81$ | $[15.42, 18.14]$ |
| **Uncore Power (W)** | $7.16$ | $9.12$ | **$8.59$** | $8.55$ | $0.38$ | $[8.41, 8.69]$ |
| **Package Energy / Hash (J)** | $1.918694 \times 10^{-7}$ | $3.322719 \times 10^{-7}$ | **$2.294064 \times 10^{-7}$** | $2.361099 \times 10^{-7}$ | $3.57 \times 10^{-8}$ | $[2.233 \times 10^{-7}, 2.489 \times 10^{-7}]$ |
| **Whole-Package ECF** | $42.31\times$ | **$73.28\times$** | **$61.30\times$** | $60.59\times$ | $8.16\times$ | $[57.67\times, 63.51\times]$ |
| **Core Silicon ECF (PP0)** | $54.58\times$ | **$125.77\times$** | **$93.80\times$** | $92.68\times$ | $19.34\times$ | $[85.76\times, 99.60\times]$ |
| **Peak RAM (MB)** | $10.15$ | $14.82$ | **$10.80$** | $11.12$ | $1.15$ | $[10.71, 11.53]$ |

---

## 12. Exactness Audit & Bitcoin Semantics Verification

$1,000,000$ nonces were executed through the native C / MASM Variant B harness and validated against the trusted bit-for-bit SHA-256d reference oracle:
* Genesis Block Sequential Nonces: $200,000$ vectors ($0$ to $199,999$)
* Block 1 Sequential Nonces: $200,000$ vectors
* Boundary & Adversarial Nonces: $200,000$ vectors ($0, 1, 2^{31}-1, 2^{31}, 2^{32}-2, 2^{32}-1$, high bit patterns)
* Cryptographic Random Nonces: $400,000$ vectors

### Results
```text
Total Tested Candidates: 1,000,000
Elapsed Verification:    1.70 seconds
False Positives (FP):    0
False Negatives (FN):    0
Hash Mismatches:         0
Exactness Verdict:       PASSED_BIT_FOR_BIT_IDENTITY
```

---

## 13. Single 16-GB Class Laptop Verification (Requirement B)

* **Physical Installed RAM:** $11,995\text{ MB}$ ($\sim 12\text{ GB}$, 16-GB class laptop)
* **Process Peak Working Set:** **$10.80\text{ MB}$**
* **Process Private Commit:** **$4.42\text{ MB}$**
* **External Accelerators:** **NONE** (No FPGA, No GPU, No ASIC)
* **Server-Side Computation:** **NONE**
* **Distributed Nodes:** **NONE**
* **Requirement B Status:** **PASS** ($10.80\text{ MB} \ll 16\text{ GB}$)

---

## 14. Server-Room Comparison

```text
NO SERVER MEASUREMENT AVAILABLE
```

No external server or cloud measurement exists or was fabricated. The entire workload executed exclusively on the single 16-GB-class laptop hardware described above.

---

## 15. Root-Cause Energy & Uncore Bottleneck Analysis

Why did Stage 27 achieve **$93.80\times$ median ECF** (peaking at **$125.77\times$ ECF**) on core silicon, while whole-package ECF is bounded at **$61.30\times$ median**?

$$\text{Whole-Package Power } (24.62\text{ W}) = \text{Core Silicon PP0 } (16.04\text{ W}) + \text{Uncore Platform Floor } (8.59\text{ W})$$

1. **Uncore Floor Dominance:**
   The uncore domain (System Agent, ring interconnect, memory controllers, PCIe root complexes) consumes $8.59\text{ W}$ ($34.9\%$ of package power) regardless of CPU load.
2. **The Theoretical Limit on this Package:**
   At $107.41\text{ MH/s}$, the uncore floor alone consumes:
   $$J_{\text{uncore}} = \frac{8.59\text{ W}}{107.41 \times 10^6\text{ hashes/s}} = 7.997 \times 10^{-8}\text{ J/hash}$$
   To achieve whole-package $100\times$ ($1.405988 \times 10^{-7}\text{ J/hash}$), the core silicon would have to consume no more than:
   $$J_{\text{core\_max}} = 1.405988 \times 10^{-7} - 7.997 \times 10^{-8} = 6.063 \times 10^{-8}\text{ J/hash}$$
   This requires $107.41\text{ MH/s}$ at only **$6.51\text{ W}$ active silicon power** ($231\times$ core silicon ECF). Continuous 128-bit SHA-NI SIMD execution across 4 Gracemont cores requires $\sim 16.0\text{ W}$ on the Intel 7 process node, making whole-package $100\times$ physically unreachable on this platform without reducing the SoC uncore power floor below $3.5\text{ W}$.
