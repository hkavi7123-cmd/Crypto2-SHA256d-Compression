# STAGE 27 — STRICT 100× ENERGY CROSSING: FINAL RESULT SUMMARY

```text
STAGE 27 RESULT

100× STATUS:
NOT ACHIEVED

Best configuration:
Variant B (Pipelined Dual-Lane MASM) on 4 Gracemont E-cores (Affinity 0x0F00) + Combined Power Isolation

CPU:
12th Gen Intel(R) Core(TM) i5-12450HX (4 P-cores, 4 E-cores, 12 logical processors)

RAM:
11,995 MB Physical RAM (~12 GB installed, 16-GB class laptop)

Peak RAM:
10.80 MB (Process Peak Working Set)

Hashrate:
107.41 MH/s (30-trial median)

Package power:
24.62 W (30-trial median)

PP0:
16.04 W (30-trial median)

Uncore:
8.59 W (30-trial median)

Energy/hash:
2.294064e-07 J/hash (30-trial median)

ECF:
61.30× (30-trial median whole-package)

30-trial median:
2.294064e-07 J/hash

30-trial ECF:
61.30×

Exact candidates:
1,000,000

FP:
0

FN:
0

Mismatches:
0

External accelerator:
NONE

Server-side computation:
NONE

16-GB REQUIREMENT:
PASS (Peak RAM 10.80 MB << 16 GB)

Incremental improvement over Stage26:
4.73% Energy/hash reduction (61.30× vs 58.39× median ECF; package power down from 26.05 W to 24.62 W; peak trial: 73.28× whole-package, 125.77× PP0)

Primary measured bottleneck:
Active silicon compute (PP0) delivers 93.80× median compression (16.04 W), peaking at 125.77× ECF (12.16 W). However, the irreducible static uncore floor (8.59 W) consumes 34.9% of total package power, bounding sustained whole-package median to 61.30× (2.294064e-07 J/hash).

Files:
research/stage27_100x/stage27_harness.c
research/stage27_100x/stage27_controller.py
research/stage27_100x/run_stage27_search.py
research/stage27_100x/run_stage27_validation.py
research/stage27_100x/analyze_stage27.py
research/stage27_100x/build_stage27.bat
tests/test_stage27_100x.py
docs/STAGE27_100X_REPORT.md
docs/STAGE27_100X_FINAL.md
results/stage27_100x/configuration_results.json
results/stage27_100x/frequency_results.json
results/stage27_100x/power_limit_results.json
results/stage27_100x/core_affinity_results.json
results/stage27_100x/batch_results.json
results/stage27_100x/rapl_validation.json
results/stage27_100x/validation_30_trials.json
results/stage27_100x/exactness_1m_audit.json
results/stage27_100x/stage27_master_summary.json
```
