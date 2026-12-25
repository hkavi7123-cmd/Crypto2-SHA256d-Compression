"""
EXPERIMENT: CORE-COUNT TOPOLOGY ISOLATION
Measures 1, 2, 3, and 4 Gracemont E-cores:
  - PKG power & J/hash
  - PP0 core power & J/hash
  - (PKG - PP0) uncore power & J_nonPP0/hash
Determines whether adding cores increases useful PP0 compute faster than uncore overhead.
Saves to experiments/package_floor_attack/topology_matrix.json
"""

import subprocess
import re
import os
import json
import time

FROZEN_BASELINE = 1.405988e-5
TARGET_100X     = 1.405988e-7

def run_topology_trial(count, threads, affinity):
    cmd = [
        "miner.exe", "--energy-optimal",
        "--threads", str(threads),
        "--count", str(count),
        "--affinity", affinity,
        "--priority", "critical"
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    out = proc.stdout

    m_tp = re.search(r"Actual Throughput:\s+([\d\.]+)\s+MH/s", out)
    m_pkg_en = re.search(r"Package Energy:\s+([\d\.]+)\s+Joules", out)
    m_pkg_pw = re.search(r"Mean Package Power:\s+([\d\.]+)\s+Watts", out)
    m_pkg_jh = re.search(r"Energy per Output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_pkg_cp = re.search(r"Compression Ratio:\s+([\d\.]+)x", out)

    m_pp0_en = re.search(r"PP0 Core Energy:\s+([\d\.]+)\s+Joules", out)
    m_pp0_pw = re.search(r"PP0 Core Power:\s+([\d\.]+)\s+Watts", out)
    m_pp0_jh = re.search(r"PP0 Energy/Output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_pp0_cp = re.search(r"PP0 Compression:\s+([\d\.]+)x", out)

    mhs = float(m_tp.group(1)) if m_tp else 0.0
    pkg_joules = float(m_pkg_en.group(1)) if m_pkg_en else 0.0
    pkg_power = float(m_pkg_pw.group(1)) if m_pkg_pw else 0.0
    pkg_jh = float(m_pkg_jh.group(1)) if m_pkg_jh else 0.0
    pkg_comp = float(m_pkg_cp.group(1)) if m_pkg_cp else 0.0

    pp0_joules = float(m_pp0_en.group(1)) if m_pp0_en else 0.0
    pp0_power = float(m_pp0_pw.group(1)) if m_pp0_pw else 0.0
    pp0_jh = float(m_pp0_jh.group(1)) if m_pp0_jh else 0.0
    pp0_comp = float(m_pp0_cp.group(1)) if m_pp0_cp else 0.0

    non_pp0_power = pkg_power - pp0_power
    non_pp0_joules = pkg_joules - pp0_joules
    non_pp0_jh = non_pp0_joules / count

    return {
        "mhs": mhs,
        "pkg_power_w": pkg_power,
        "pp0_power_w": pp0_power,
        "non_pp0_power_w": non_pp0_power,
        "pkg_j_per_hash": pkg_jh,
        "pp0_j_per_hash": pp0_jh,
        "non_pp0_j_per_hash": non_pp0_jh,
        "pkg_compression": pkg_comp,
        "pp0_compression": pp0_comp
    }

def main():
    print("=" * 100)
    print("STARTING CORE-COUNT TOPOLOGY ISOLATION EXPERIMENT")
    print("Testing: 1, 2, 3, 4 Gracemont E-Cores (5 trials each, N = 30,000,000)")
    print("=" * 100)

    topologies = [
        {"name": "1_Ecore_Core8",        "threads": 1, "affinity": "0100", "count": 20000000},
        {"name": "2_Ecores_Core8_9",     "threads": 2, "affinity": "0300", "count": 25000000},
        {"name": "3_Ecores_Core8_9_10",  "threads": 3, "affinity": "0700", "count": 30000000},
        {"name": "4_Ecores_Core8_9_10_11","threads": 4, "affinity": "0F00", "count": 30000000}
    ]

    records = []
    for topo in topologies:
        print(f"\n---> Evaluating Topology: {topo['name']} ({topo['threads']} cores, mask 0x{topo['affinity']})...")
        trials = []
        for tr in range(1, 6):
            res = run_topology_trial(topo["count"], topo["threads"], topo["affinity"])
            res["trial_idx"] = tr
            trials.append(res)
            print(f"  Trial #{tr}: {res['mhs']:6.2f} MH/s | PKG: {res['pkg_power_w']:5.2f} W, {res['pkg_j_per_hash']:12.6e} J/h ({res['pkg_compression']:5.2f}x) | PP0: {res['pp0_power_w']:5.2f} W ({res['pp0_compression']:6.2f}x) | (PKG-PP0): {res['non_pp0_power_w']:4.2f} W ({res['non_pp0_j_per_hash']:12.6e} J/h)")
            time.sleep(0.05)

        n = len(trials)
        mean_mhs = sum(t["mhs"] for t in trials) / n
        mean_pkg_pw = sum(t["pkg_power_w"] for t in trials) / n
        mean_pp0_pw = sum(t["pp0_power_w"] for t in trials) / n
        mean_non_pp0_pw = sum(t["non_pp0_power_w"] for t in trials) / n
        mean_pkg_jh = sum(t["pkg_j_per_hash"] for t in trials) / n
        mean_pp0_jh = sum(t["pp0_j_per_hash"] for t in trials) / n
        mean_non_pp0_jh = sum(t["non_pp0_j_per_hash"] for t in trials) / n

        rec = {
            "topology": topo["name"],
            "cores": topo["threads"],
            "affinity_mask": topo["affinity"],
            "summary": {
                "mean_mhs": mean_mhs,
                "pkg_power_w": mean_pkg_pw,
                "pp0_power_w": mean_pp0_pw,
                "non_pp0_power_w": mean_non_pp0_pw,
                "pkg_j_per_hash": mean_pkg_jh,
                "pp0_j_per_hash": mean_pp0_jh,
                "non_pp0_j_per_hash": mean_non_pp0_jh,
                "pkg_compression": FROZEN_BASELINE / mean_pkg_jh,
                "pp0_compression": FROZEN_BASELINE / mean_pp0_jh
            },
            "trials": trials
        }
        records.append(rec)

    out_payload = {
        "frozen_baseline": FROZEN_BASELINE,
        "target_100x": TARGET_100X,
        "topologies": records
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "topology_matrix.json")
    with open(out_path, "w") as f:
        json.dump(out_payload, f, indent=2)
    print(f"\n[DONE] Saved core topology matrix to: {out_path}")

if __name__ == "__main__":
    main()
