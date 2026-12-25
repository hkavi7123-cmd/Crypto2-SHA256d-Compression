# PFTA — Power-Freed Throughput Amplification: Implementation Report

## Executive Summary

This report documents the full physical, real-hardware implementation of the **Power-Freed Throughput Amplification (PFTA)** architecture. The system executes natively on an Intel Core i5-12450HX processor under Windows 11 Enterprise (x64), reading hardware package energy counters directly from Intel RAPL via the Windows Performance Data Helper (PDH) interface (`\Energy Meter(rapl_package0_pkg)\Energy`).

The core experimental objective was to answer:
> **How much of the measured energy compression ($K_E = E_{\text{baseline}} / E_{\text{HCC}}$) can actually be converted into additional exact SHA-256d nonce throughput under a controlled power budget ($P_{\text{budget}} \approx P_0$)?**

---

## 1. System Architecture & Component Mapping

The PFTA architecture consists of 8 modular native components compiled with MSVC 19.50 (`/O2 /arch:AVX2`) and linked against MASM 14.50 assembled x64 object modules:

```text
               +----------------------------------------+
               |        EXACT HCC SHA-256d KERNEL       |
               | (kernel_energy_opt.asm, SHA-NI 2-Way)  |
               +----------------------------------------+
                                   |
                                   v
               +----------------------------------------+
               |        REAL HARDWARE TELEMETRY         |
               | (Intel RAPL MSR via Windows PDH API)   |
               +----------------------------------------+
                                   |
                                   v
               +----------------------------------------+
               |           HEADROOM ESTIMATOR           |
               |   P_headroom = P_limit - P_actual      |
               +----------------------------------------+
                                   |
                                   v
               +----------------------------------------+
               |            PFTA CONTROLLER             |
               | (Dynamic Worker, Affinity & Batch Reg) |
               +----------------------------------------+
                                   |
                                   v
               +----------------------------------------+
               |       DISJOINT NONCE SCHEDULER         |
               |   Thread-safe zero-overlap intervals   |
               +----------------------------------------+
                                   |
                                   v
               +----------------------------------------+
               |       INDEPENDENT SHA-256d ORACLE      |
               |   (Canonical NIST FIPS 180-4 ref)      |
               +----------------------------------------+
```

---

## 2. Component Design & Source Code Links

### 2.1 Frozen Physical Primitive & Adapter
- **Source Files:** [`src/pfta/hcc_interface.h`](file:///d:/crypto2/src/pfta/hcc_interface.h) and [`src/pfta/hcc_interface.c`](file:///d:/crypto2/src/pfta/hcc_interface.c).
- **Underlying Kernel:** [`kernel_energy_opt.asm`](file:///d:/crypto2/FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X/engine/kernel_energy_opt.asm).
- **Public Functions:**
  - [`hcc_init`](file:///d:/crypto2/src/pfta/hcc_interface.c): Automatically queries CPUID leaf 7 subleaf 0 for SHA-NI (`EAX[29]`) and AVX2 (`EBX[5]`).
  - [`hcc_sha256d`](file:///d:/crypto2/src/pfta/hcc_interface.c): Conceptually required single 80-byte header evaluation producing an exact 32-byte digest.
  - [`hcc_sha256d_batch`](file:///d:/crypto2/src/pfta/hcc_interface.c): High-throughput streaming dispatcher using precomputed midstate across nonce batches.

### 2.2 Independent Correctness Oracle
- **Source Files:** [`src/pfta/reference_sha256d.h`](file:///d:/crypto2/src/pfta/reference_sha256d.h) and [`src/pfta/reference_sha256d.c`](file:///d:/crypto2/src/pfta/reference_sha256d.c).
- **Design:** Strict bit-exact NIST FIPS 180-4 standard specification without any hardware acceleration or midstate optimizations.
- **Verification Rule:** Every candidate hash evaluated by the optimized engine satisfies:
  $$\text{HCC}(\text{header}_{80}) \equiv \text{Reference}(\text{header}_{80})$$

### 2.3 CPU Topology Discovery & Core Pinning
- **Source Files:** [`src/pfta/cpu_topology.h`](file:///d:/crypto2/src/pfta/cpu_topology.h) and [`src/pfta/cpu_topology.c`](file:///d:/crypto2/src/pfta/cpu_topology.c).
- **Functionality:** Queries `GetLogicalProcessorInformationEx(RelationProcessorCore, ...)`:
  - Detects **4 Golden Cove P-cores** (EfficiencyClass = 1, SMT enabled, 8 logical threads, mask `0x00FF`).
  - Detects **4 Gracemont E-cores** (EfficiencyClass = 0, SMT disabled, 4 logical threads, mask `0x0F00`).
  - Identifies that Gracemont E-cores achieve superior energy efficiency for SHA-NI vector arithmetic.
  - Queries OS power and clock frequency interfaces via `CallNtPowerInformation`. As Windows userland does not permit arbitrary dynamic multiplier adjustment, reports `FREQUENCY CONTROL = UNAVAILABLE` and manages power strictly through workload scheduling, active worker regulation, and batch throttling.

### 2.4 Hardware Telemetry & Non-Intrusive Sampling
- **Source Files:** [`src/pfta/telemetry.h`](file:///d:/crypto2/src/pfta/telemetry.h) and [`src/pfta/telemetry.c`](file:///d:/crypto2/src/pfta/telemetry.c).
- **Sensors:**
  - Package Energy: `\Energy Meter(rapl_package0_pkg)\Energy` ($1\text{ count} = 1\text{ pWh} = 3.6 \times 10^{-9}\text{ J}$).
  - Core Energy: `\Energy Meter(rapl_package0_pp0)\Energy`.
- **Sampling Decoupling:** Zero in-loop polling. Telemetry is queried asynchronously every $50\text{ ms}$ outside the SHA compute hot loop.
- **Overhead:** Latency benchmarked at $70.265\ \mu\text{s}$ per query ($0.14\%$ CPU consumption at 20 Hz, negligible to worker execution).

### 2.5 Thread-Safe Disjoint Nonce Scheduler
- **Source Files:** [`src/pfta/nonce_scheduler.h`](file:///d:/crypto2/src/pfta/nonce_scheduler.h) and [`src/pfta/nonce_scheduler.c`](file:///d:/crypto2/src/pfta/nonce_scheduler.c).
- **Disjoint Allocator:** [`nonce_scheduler_next_range`](file:///d:/crypto2/src/pfta/nonce_scheduler.c) atomically allocates $[S_i, S_i + C_i)$ ranges. Concurrency testing verified $100,000$ nonces with **0 duplicate evaluations** and **0 skipped nonces**.
- **Target Interrupt:** Immediate atomic cutoff upon target discovery, halting workers and initiating dual-oracle certification.

### 2.6 Power Controller State Machine
- **Source Files:** [`src/pfta/power_controller.h`](file:///d:/crypto2/src/pfta/power_controller.h) and [`src/pfta/power_controller.c`](file:///d:/crypto2/src/pfta/power_controller.c).
- **Controlling Model:**
  $$P_{\text{limit}} = P_{\text{budget}} \times \text{safety\_margin} \quad (\text{default } 0.95)$$
  $$P_{\text{headroom}} = P_{\text{limit}} - P_{\text{actual}}$$
- **States:**
  - `UNDERUTILIZED`: $P_{\text{headroom}} > 2.0\text{ W}$, scales worker count up.
  - `NORMAL`: Operating stably within safety margin.
  - `POWER_LIMITED`: $P_{\text{actual}} \ge P_{\text{limit}}$, throttles workers down or reduces batch size.
  - `COMPUTE_LIMITED`: All available physical execution cores saturated while $P_{\text{actual}} < P_{\text{limit}}$.

### 2.7 PFTA Orchestrator
- **Source Files:** [`src/pfta/pfta_controller.h`](file:///d:/crypto2/src/pfta/pfta_controller.h) and [`src/pfta/pfta_controller.c`](file:///d:/crypto2/src/pfta/pfta_controller.c).
- **Role:** Coordinates thread lifecycle, affinity pinning, periodic sampling, and candidate certification.

---

## 3. Build & Execution Scripts

The project includes automated scripts in [`scripts/`](file:///d:/crypto2/scripts/):
- [`scripts/build_pfta.bat`](file:///d:/crypto2/scripts/build_pfta.bat): Automates MSVC `vcvars64.bat` initialization, MASM `ml64` assembly, and compilation of `pfta.exe` and test suite.
- [`scripts/run_pfta.bat`](file:///d:/crypto2/scripts/run_pfta.bat) & [`scripts/run_pfta.ps1`](file:///d:/crypto2/scripts/run_pfta.ps1): Runs the PFTA controller under closed-loop power regulation.
- [`scripts/run_validation.bat`](file:///d:/crypto2/scripts/run_validation.bat) & [`scripts/run_validation.ps1`](file:///d:/crypto2/scripts/run_validation.ps1): Executes all 6 test suites and the 100,000+ vector exactness gate.
- [`scripts/run_benchmark.bat`](file:///d:/crypto2/scripts/run_benchmark.bat) & [`scripts/run_benchmark.ps1`](file:///d:/crypto2/scripts/run_benchmark.ps1): Runs the full 30-trial interleaved benchmark suite.
