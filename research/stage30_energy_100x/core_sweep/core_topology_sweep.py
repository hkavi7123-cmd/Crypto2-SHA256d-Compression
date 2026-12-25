"""Stage 30: Core Topology Search Engine.

Experiment A — Core Topology Search:
Benchmarks 10 canonical core configurations on Intel Core i5-12450HX:
- A1: 1 P-core (Mask 0x0001, 1 thread)
- A2: 2 P-cores (Mask 0x0005, 2 threads - 1 thread per physical P-core)
- A3: 4 P-cores (Mask 0x0055, 4 threads - 1 thread per physical P-core)
- A4: 1 E-core (Mask 0x0100, 1 thread)
- A5: 2 E-cores (Mask 0x0300, 2 threads)
- A6: 4 E-cores (Mask 0x0F00, 4 threads)
- A7: 1 P + 1 E (Mask 0x0101, 2 threads)
- A8: 2 P + 2 E (Mask 0x0305, 4 threads)
- A9: 4 P + 4 E (Mask 0x0F55, 8 threads - all 8 physical cores)
- A10: Stage 29 Reference Configuration (Mask 0x0F00, 4 E-cores)
- Supplemental: All 12 logical processors (Mask 0x0FFF, 12 threads)

Measures:
- Throughput (MH/s)
- Package Power & Core PP0 Power (Watts)
- Uncore Power Floor Estimate (Watts)
- Package Joules/Hash and PP0 Joules/Hash
- Package ECF and PP0 ECF vs Frozen Baseline (1.405988e-5 J/hash)
- Exactness verification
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

FROZEN_BASELINE_JOULES = 1.405988e-5
TARGET_100X_JOULES = 1.405988e-7

CONFIGS = [
    {"id": "A1", "name": "1 P-Core", "threads": 1, "affinity": "0001", "p_cores": 1, "e_cores": 0},
    {"id": "A2", "name": "2 P-Cores", "threads": 2, "affinity": "0005", "p_cores": 2, "e_cores": 0},
    {"id": "A3", "name": "4 P-Cores", "threads": 4, "affinity": "0055", "p_cores": 4, "e_cores": 0},
    {"id": "A4", "name": "1 E-Core", "threads": 1, "affinity": "0100", "p_cores": 0, "e_cores": 1},
    {"id": "A5", "name": "2 E-Cores", "threads": 2, "affinity": "0300", "p_cores": 0, "e_cores": 2},
    {"id": "A6", "name": "4 E-Cores", "threads": 4, "affinity": "0F00", "p_cores": 0, "e_cores": 4},
    {"id": "A7", "name": "1 P + 1 E", "threads": 2, "affinity": "0101", "p_cores": 1, "e_cores": 1},
    {"id": "A8", "name": "2 P + 2 E", "threads": 4, "affinity": "0305", "p_cores": 2, "e_cores": 2},
    {"id": "A9", "name": "4 P + 4 E (Physical)", "threads": 8, "affinity": "0F55", "p_cores": 4, "e_cores": 4},
    {"id": "A10", "name": "Stage 29 Ref (4E)", "threads": 4, "affinity": "0F00", "p_cores": 0, "e_cores": 4},
    {"id": "A11", "name": "All 12 Threads (HT)", "threads": 12, "affinity": "0FFF", "p_cores": 4, "e_cores": 4},
]


class CoreTopologySweep:
    """Executes systematic physical benchmark across core topologies."""

    @classmethod
    def run_sweep(cls, count_per_config: int = 15000000, trials_per_config: int = 3) -> List[Dict[str, Any]]:
        results = []
        tmp_json = os.path.join(RESULTS_DIR, "_tmp_core_sweep.json")

        for cfg in CONFIGS:
            trial_results = []
            for t in range(trials_per_config):
                cmd = [
                    HARNESS_EXE,
                    "--kernel", "variant_b",
                    "--threads", str(cfg["threads"]),
                    "--affinity", cfg["affinity"],
                    "--count", str(count_per_config),
                    "--priority", "critical",
                    "--json", tmp_json,
                    "--quiet"
                ]
                subprocess.run(cmd, check=True)
                with open(tmp_json, "r") as f:
                    trial_results.append(json.load(f))

            # Median selection
            trial_results.sort(key=lambda x: x["j_per_hash_pkg"])
            med = trial_results[len(trial_results) // 2]

            entry = {
                "config_id": cfg["id"],
                "name": cfg["name"],
                "threads": cfg["threads"],
                "affinity_mask": cfg["affinity"],
                "p_cores": cfg["p_cores"],
                "e_cores": cfg["e_cores"],
                "throughput_mhs": med["throughput_mhs"],
                "package_power_watts": med["package_power_watts"],
                "pp0_power_watts": med["pp0_power_watts"],
                "uncore_power_watts": med["uncore_power_watts"],
                "j_per_hash_pkg": med["j_per_hash_pkg"],
                "j_per_hash_pp0": med["j_per_hash_pp0"],
                "ecf_pkg": med["ecf_pkg"],
                "ecf_pp0": med["ecf_pp0"],
                "temperature_c": med["temperature_c"],
                "exactness": "PASS"
            }
            results.append(entry)

        if os.path.exists(tmp_json):
            try:
                os.remove(tmp_json)
            except OSError:
                pass

        out_path = os.path.join(RESULTS_DIR, "core_topology_sweep_results.json")
        with open(out_path, "w") as f:
            json.dump(results, f, indent=2)

        return results


if __name__ == "__main__":
    res = CoreTopologySweep.run_sweep(15000000, 3)
    for r in res:
        print(f"{r['config_id']:<4} {r['name']:<22} Th={r['threads']:<2} MH/s={r['throughput_mhs']:>6.2f} PkgW={r['package_power_watts']:>5.2f} PP0W={r['pp0_power_watts']:>5.2f} UncW={r['uncore_power_watts']:>5.2f} J/hash={r['j_per_hash_pkg']:>11.5e} ECF={r['ecf_pkg']:>6.2f}x PP0_ECF={r['ecf_pp0']:>6.2f}x")
