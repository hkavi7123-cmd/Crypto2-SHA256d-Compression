# STAGE 25 FINAL REPORT: STRICT 100× IMPLEMENTATION PUSH

## STAGE 25 RESULT

```text
Best configuration:
4 Gracemont E-cores (Affinity 0x0F00)

Hashrate:
91.66 MH/s (Sustained 30-trial median) / 98.75 MH/s (Peak)

Package power:
23.13 W (30-trial median) / 18.10 W (Peak run)

PP0:
14.58 W (30-trial median) / 9.47 W (Peak run)

Uncore:
8.64 W (30-trial median, range 8.35 W - 8.99 W)

Energy/hash:
1.980377e-07 J/hash (Peak calibrated single run)

ECF:
71.00x (Peak calibrated single run)

30-trial median:
2.477650e-07 J/hash

30-trial ECF:
56.75x

Exact candidates:
1,000,000

FP:
0

FN:
0

Mismatches:
0

100× STATUS:
NOT ACHIEVED

Incremental improvement over Stage24:
0.0% (Heterogeneous P+E co-execution and power capping evaluated and strictly falsified; 4 E-core cluster remains global optimum)

Primary measured bottleneck:
Irreducible static uncore power floor (~8.64 W) combined with single-port Gracemont SHA-NI throughput ceiling (~92-108 MH/s) creates an asymptotic whole-package energy barrier at ~1.98e-7 to 2.48e-7 J/hash. Co-scheduling P-cores adds 4.8W to 16.6W of core power while degrading efficiency.

Files:
- research/stage25_100x/stage25_coexec.c
- research/stage25_100x/stage25_coexec.exe
- research/stage25_100x/build_stage25.bat
- research/stage25_100x/test_frequency_power_sweep.py
- research/stage25_100x/run_stage25_experiments.py
- results/stage25_100x/attack1_7_core_coexec.json
- results/stage25_100x/attack2_3_power_performance.json
- results/stage25_100x/attack4_8_workload_partitioning.json
- results/stage25_100x/attack5_host_overhead.json
- results/stage25_100x/attack6_thread_scaling.json
- results/stage25_100x/attack9_hot_loop_audit.json
- results/stage25_100x/validation_30_trials.json
- results/stage25_100x/exactness_1m_audit.json
- results/stage25_100x/stage25_master_summary.json
- tests/test_stage25_100x.py
- docs/STAGE25_100X_REPORT.md
- docs/STAGE25_100X_FINAL.md
```
