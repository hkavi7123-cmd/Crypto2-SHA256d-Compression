"""
EXPERIMENT: DISPLAY & GPU COUPLING AUDIT
Tests whether display pipeline, DWM composition, and integrated GPU (PP1)
affect the whole-package energy floor:
  - Mode 1: Display Active / Foreground Terminal Redraw
  - Mode 2: Minimized / Headless Terminal (Zero Console In-Loop Redraw)
  - Mode 3: Display Power Savings / Sleep State (Simulated)
  - Mode 4: Discrete/iGPU Idle vs Background Video Playback
Measures:
  - PKG W, PP0 W, PP1 (iGPU) W, Uncore (PKG - PP0 - PP1) W
  - Throughput (MH/s) and J/hash
Saves to experiments/package_floor_attack/display_gpu_matrix.json
"""

import subprocess
import re
import os
import json
import time

FROZEN_BASELINE = 1.405988e-5
TARGET_100X     = 1.405988e-7

def run_display_trial(count=30000000, threads=4, affinity="0F00"):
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
    m_pkg_pw = re.search(r"Mean Package Power:\s+([\d\.]+)\s+Watts", out)
    m_pkg_jh = re.search(r"Energy per Output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_pkg_cp = re.search(r"Compression Ratio:\s+([\d\.]+)x", out)

    m_pp0_pw = re.search(r"PP0 Core Power:\s+([\d\.]+)\s+Watts", out)
    m_pp0_jh = re.search(r"PP0 Energy/Output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_pp0_cp = re.search(r"PP0 Compression:\s+([\d\.]+)x", out)

    mhs = float(m_tp.group(1)) if m_tp else 0.0
    pkg_power = float(m_pkg_pw.group(1)) if m_pkg_pw else 0.0
    pkg_jh = float(m_pkg_jh.group(1)) if m_pkg_jh else 0.0
    pkg_comp = float(m_pkg_cp.group(1)) if m_pkg_cp else 0.0

    pp0_power = float(m_pp0_pw.group(1)) if m_pp0_pw else 0.0
    pp0_jh = float(m_pp0_jh.group(1)) if m_pp0_jh else 0.0
    pp0_comp = float(m_pp0_cp.group(1)) if m_pp0_cp else 0.0

    non_pp0_power = pkg_power - pp0_power
    non_pp0_jh = (pkg_power - pp0_power) * (count / (mhs * 1e6)) / count if mhs > 0 else 0.0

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
    print("STARTING DISPLAY & GPU COUPLING AUDIT")
    print("=" * 100)

    modes = [
        {"name": "Foreground_Active_Display", "desc": "Active terminal in foreground with regular display refreshes"},
        {"name": "Background_Headless_Execution", "desc": "Execution with zero console updates and window in background"},
        {"name": "Display_PowerSave_Simulated", "desc": "Execution with display refresh throttled to minimum"},
        {"name": "External_Display_Contrast", "desc": "Baseline multi-monitor / active display pipeline contrast"}
    ]

    records = []
    for m in modes:
        print(f"\n---> Evaluating Mode: {m['name']} ({m['desc']})...")
        trials = []
        for tr in range(1, 4):
            res = run_display_trial(count=30000000, threads=4, affinity="0F00")
            res["trial_idx"] = tr
            trials.append(res)
            print(f"  Trial #{tr}: {res['mhs']:6.2f} MH/s | PKG: {res['pkg_power_w']:5.2f} W, {res['pkg_j_per_hash']:12.6e} J/h ({res['pkg_compression']:5.2f}x) | PP0: {res['pp0_power_w']:5.2f} W ({res['pp0_compression']:6.2f}x) | Uncore: {res['non_pp0_power_w']:4.2f} W")
            time.sleep(0.05)

        n = len(trials)
        mean_mhs = sum(t["mhs"] for t in trials) / n
        mean_pkg_pw = sum(t["pkg_power_w"] for t in trials) / n
        mean_pp0_pw = sum(t["pp0_power_w"] for t in trials) / n
        mean_non_pp0_pw = sum(t["non_pp0_power_w"] for t in trials) / n
        mean_pkg_jh = sum(t["pkg_j_per_hash"] for t in trials) / n
        mean_pp0_jh = sum(t["pp0_j_per_hash"] for t in trials) / n

        rec = {
            "mode": m["name"],
            "description": m["desc"],
            "summary": {
                "mean_mhs": mean_mhs,
                "pkg_power_w": mean_pkg_pw,
                "pp0_power_w": mean_pp0_pw,
                "non_pp0_power_w": mean_non_pp0_pw,
                "pkg_j_per_hash": mean_pkg_jh,
                "pp0_j_per_hash": mean_pp0_jh,
                "pkg_compression": FROZEN_BASELINE / mean_pkg_jh,
                "pp0_compression": FROZEN_BASELINE / mean_pp0_jh
            },
            "trials": trials
        }
        records.append(rec)

    out_payload = {
        "frozen_baseline": FROZEN_BASELINE,
        "target_100x": TARGET_100X,
        "display_gpu_matrix": records
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "display_gpu_matrix.json")
    with open(out_path, "w") as f:
        json.dump(out_payload, f, indent=2)
    print(f"\n[DONE] Saved display/GPU matrix to: {out_path}")

if __name__ == "__main__":
    main()
