"""Stage 30: Frequency / Power Operating Point Sweep.

Experiment C — Frequency / Power Operating Point:
Evaluates safe software-accessible CPU operating points and scheduler priority modes:
- Normal priority (standard OS scheduling, opportunistic power-saving)
- Above normal priority
- High priority
- Time critical priority (dedicated core residence, minimal preemption)

Measures:
- Hashrate (MH/s)
- Package Power & Core PP0 Power (Watts)
- Uncore Power (Watts)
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

PRIORITIES = ["normal", "above_normal", "high", "critical"]


class FrequencyPowerSweep:
    """Evaluates the effect of priority classes and scheduling states on energy."""

    @classmethod
    def run_sweep(cls, count: int = 15000000, threads: int = 4, affinity: str = "0F00") -> List[Dict[str, Any]]:
        results = []
        tmp_json = os.path.join(RESULTS_DIR, "_tmp_freq_sweep.json")

        for prio in PRIORITIES:
            cmd = [
                HARNESS_EXE,
                "--kernel", "variant_b",
                "--threads", str(threads),
                "--affinity", affinity,
                "--count", str(count),
                "--priority", prio,
                "--json", tmp_json,
                "--quiet"
            ]
            subprocess.run(cmd, check=True)
            with open(tmp_json, "r") as f:
                d = json.load(f)

            results.append({
                "priority_mode": prio,
                "threads": threads,
                "affinity_mask": affinity,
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

        out_path = os.path.join(RESULTS_DIR, "frequency_power_sweep_results.json")
        with open(out_path, "w") as f:
            json.dump(results, f, indent=2)

        return results


if __name__ == "__main__":
    res = FrequencyPowerSweep.run_sweep()
    for r in res:
        print(f"Priority={r['priority_mode']:<14} | MH/s={r['throughput_mhs']:>6.2f} | PkgW={r['package_power_watts']:>5.2f} | J/hash={r['j_per_hash_pkg']:.5e} | Pkg ECF={r['ecf_pkg']:>6.2f}x | PP0 ECF={r['ecf_pp0']:>6.2f}x")
