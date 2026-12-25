"""Stage 30: Batch Size Optimization Engine.

Experiment D — Batch Size Optimization:
Benchmarks exact workload batch sizes:
- 10,000
- 100,000
- 1,000,000
- 5,000,000
- 10,000,000
- 25,000,000
- 50,000,000

Measures:
- Startup / Initialization elapsed time and energy (E_init)
- Execution elapsed time and energy (E_exec)
- Cleanup elapsed time and energy (E_cleanup)
- Total package energy (E_total)
- Steady-state J/hash vs Amortized J/hash
- Hashrate (MH/s)
- Peak Working Set RAM (MB)
- Temperature (C)
"""

import os
import sys
import json
import subprocess
from typing import Dict, Any, List

ROOT_DIR = os.path.abspath(".")
HARNESS_EXE = os.path.join(ROOT_DIR, "research", "stage27_100x", "stage27_harness.exe")
RESULTS_DIR = os.path.join(ROOT_DIR, "results", "stage30_energy_100x")
os.makedirs(RESULTS_DIR, exist_ok=True)

BATCH_SIZES = [
    10000,
    100000,
    1000000,
    5000000,
    10000000,
    25000000,
    50000000,
]


class BatchSizeSweep:
    """Evaluates the effect of workload batch size on amortized vs steady-state energy."""

    @classmethod
    def run_sweep(cls, threads: int = 4, affinity: str = "0F00") -> List[Dict[str, Any]]:
        results = []
        tmp_json = os.path.join(RESULTS_DIR, "_tmp_batch_sweep.json")

        for count in BATCH_SIZES:
            cmd = [
                HARNESS_EXE,
                "--kernel", "variant_b",
                "--threads", str(threads),
                "--affinity", affinity,
                "--count", str(count),
                "--priority", "critical",
                "--json", tmp_json,
                "--quiet"
            ]
            subprocess.run(cmd, check=True)
            with open(tmp_json, "r") as f:
                raw = f.read().replace(": inf,", ": 0.0,").replace(": -inf,", ": 0.0,").replace(": nan,", ": 0.0,")
                d = json.loads(raw)

            results.append({
                "workload_hashes": count,
                "elapsed_seconds": d["elapsed_seconds"],
                "throughput_mhs": d["throughput_mhs"],
                "package_power_watts": d["package_power_watts"],
                "pp0_power_watts": d["pp0_power_watts"],
                "uncore_power_watts": d["uncore_power_watts"],
                "init_pkg_joules": d["init_pkg_joules"],
                "exec_pkg_joules": d["exec_pkg_joules"],
                "cleanup_pkg_joules": d["cleanup_pkg_joules"],
                "total_pkg_joules": d["total_pkg_joules"],
                "steady_state_j_per_hash": d["steady_state_j_per_hash"],
                "amortized_j_per_hash": d["amortized_j_per_hash"],
                "ecf_pkg_steady_state": d["ecf_pkg"],
                "ecf_pkg_amortized": d["amortized_ecf_pkg"],
                "peak_ram_mb": d["peak_working_set_mb"],
                "temperature_c": d["temperature_c"]
            })

        if os.path.exists(tmp_json):
            try:
                os.remove(tmp_json)
            except OSError:
                pass

        out_path = os.path.join(RESULTS_DIR, "batch_size_sweep_results.json")
        with open(out_path, "w") as f:
            json.dump(results, f, indent=2)

        return results


if __name__ == "__main__":
    res = BatchSizeSweep.run_sweep()
    for r in res:
        print(f"Batch={r['workload_hashes']:>10,} | MH/s={r['throughput_mhs']:>6.2f} | Steady J/hash={r['steady_state_j_per_hash']:.5e} (ECF={r['ecf_pkg_steady_state']:.2f}x) | Amort J/hash={r['amortized_j_per_hash']:.5e} (ECF={r['ecf_pkg_amortized']:.2f}x) | RAM={r['peak_ram_mb']:.2f}MB")
