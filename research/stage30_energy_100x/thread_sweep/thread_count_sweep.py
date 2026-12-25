"""Stage 30: Thread Count Sweep Engine.

Experiment B — Thread Count Sweep:
Benchmarks 1, 2, 3, 4, 5, 6, 7, 8 logical worker threads:
- On Gracemont E-cores (1..4 threads)
- On Golden Cove P-cores (1..8 threads)
- Across hybrid P+E distributions (1P+1E, 2P+2E, 4P+4E)

Measures:
- Throughput (MH/s)
- Package Power (Watts), PP0 Power (Watts), Uncore Power (Watts)
- Package Joules/Hash and PP0 Joules/Hash
- Package ECF vs Frozen Baseline (1.405988e-5 J/hash)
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

THREAD_CONFIGS = [
    # E-core scale: 1 to 4 threads
    {"threads": 1, "affinity": "0100", "core_type": "E-Core"},
    {"threads": 2, "affinity": "0300", "core_type": "E-Core"},
    {"threads": 3, "affinity": "0700", "core_type": "E-Core"},
    {"threads": 4, "affinity": "0F00", "core_type": "E-Core"},
    # P-core scale: 1 to 4 physical cores
    {"threads": 1, "affinity": "0001", "core_type": "P-Core"},
    {"threads": 2, "affinity": "0005", "core_type": "P-Core"},
    {"threads": 3, "affinity": "0015", "core_type": "P-Core"},
    {"threads": 4, "affinity": "0055", "core_type": "P-Core"},
    # P-core Hyperthreading: 5 to 8 threads
    {"threads": 6, "affinity": "003F", "core_type": "P-Core-HT"},
    {"threads": 8, "affinity": "00FF", "core_type": "P-Core-HT"},
    # Hybrid configurations
    {"threads": 6, "affinity": "030F", "core_type": "Hybrid 4P+2E"},
    {"threads": 8, "affinity": "0F55", "core_type": "Hybrid 4P+4E"},
]


class ThreadCountSweep:
    """Evaluates energy efficiency scaling across thread counts."""

    @classmethod
    def run_sweep(cls, count: int = 15000000) -> List[Dict[str, Any]]:
        results = []
        tmp_json = os.path.join(RESULTS_DIR, "_tmp_thread_sweep.json")

        for cfg in THREAD_CONFIGS:
            cmd = [
                HARNESS_EXE,
                "--kernel", "variant_b",
                "--threads", str(cfg["threads"]),
                "--affinity", cfg["affinity"],
                "--count", str(count),
                "--priority", "critical",
                "--json", tmp_json,
                "--quiet"
            ]
            subprocess.run(cmd, check=True)
            with open(tmp_json, "r") as f:
                d = json.load(f)

            results.append({
                "threads": cfg["threads"],
                "affinity_mask": cfg["affinity"],
                "core_type": cfg["core_type"],
                "throughput_mhs": d["throughput_mhs"],
                "package_power_watts": d["package_power_watts"],
                "pp0_power_watts": d["pp0_power_watts"],
                "uncore_power_watts": d["uncore_power_watts"],
                "j_per_hash_pkg": d["j_per_hash_pkg"],
                "j_per_hash_pp0": d["j_per_hash_pp0"],
                "ecf_pkg": d["ecf_pkg"],
                "ecf_pp0": d["ecf_pp0"]
            })

        if os.path.exists(tmp_json):
            try:
                os.remove(tmp_json)
            except OSError:
                pass

        out_path = os.path.join(RESULTS_DIR, "thread_count_sweep_results.json")
        with open(out_path, "w") as f:
            json.dump(results, f, indent=2)

        return results
