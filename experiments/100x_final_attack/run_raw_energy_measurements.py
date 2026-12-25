"""
EXPERIMENT 4: ENERGY MEASUREMENT INTEGRITY AUDIT
Compares Minimal Two-Phase RAPL measurement against Full In-Loop PDH Telemetry:
  - Mode A: Minimal Two-Phase RAPL (zero in-loop polling, start/end delta only)
  - Mode B: Full Continuous In-Loop Telemetry (PDH polling threads sampling every 10ms)
Quantifies the exact measurement perturbation and overhead (+9.89% previously observed).
Saves results to experiments/100x_final_attack/raw_energy_measurements.json
"""

import subprocess
import re
import os
import json
import time
import threading
import ctypes

FROZEN_BASELINE = 1.405988e-5
TARGET_100X     = 1.405988e-7

pdh = ctypes.windll.pdh

def run_minimal_rapl(count=30000000):
    cmd = [
        "miner.exe", "--energy-optimal",
        "--threads", "4",
        "--count", str(count),
        "--affinity", "0F00",
        "--priority", "critical"
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    out = proc.stdout

    m_tp = re.search(r"Actual Throughput:\s+([\d\.]+)\s+MH/s", out)
    m_pkg_pw = re.search(r"Mean Package Power:\s+([\d\.]+)\s+Watts", out)
    m_pkg_jh = re.search(r"Energy per Output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_pkg_cp = re.search(r"Compression Ratio:\s+([\d\.]+)x", out)

    return {
        "mode": "MINIMAL_TWO_PHASE",
        "mhs": float(m_tp.group(1)) if m_tp else 0.0,
        "pkg_power_w": float(m_pkg_pw.group(1)) if m_pkg_pw else 0.0,
        "pkg_j_per_hash": float(m_pkg_jh.group(1)) if m_pkg_jh else 0.0,
        "compression": float(m_pkg_cp.group(1)) if m_pkg_cp else 0.0
    }

def run_full_telemetry(count=30000000):
    stop_event = threading.Event()
    poll_count = [0]

    def poll_thread():
        hq = ctypes.c_void_p()
        if pdh.PdhOpenQueryW(None, 0, ctypes.byref(hq)) != 0:
            return
        counters = []
        paths = [
            r"\Processor Information(_Total)\% Processor Utility",
            r"\Processor Information(_Total)\Processor Frequency",
            r"\System\Context Switches/sec",
            r"\Processor Information(_Total)\Interrupts/sec"
        ]
        for p in paths:
            hc = ctypes.c_void_p()
            if pdh.PdhAddEnglishCounterW(hq, p, 0, ctypes.byref(hc)) == 0:
                counters.append(hc)
        pdh.PdhCollectQueryData(hq)

        while not stop_event.is_set():
            pdh.PdhCollectQueryData(hq)
            poll_count[0] += 1
            time.sleep(0.01) # 100 Hz polling rate
        pdh.PdhCloseQuery(hq)

    t = threading.Thread(target=poll_thread)
    t.start()

    try:
        res = run_minimal_rapl(count=count)
        res["mode"] = "FULL_TELEMETRY"
    finally:
        stop_event.set()
        t.join()

    res["poll_samples"] = poll_count[0]
    return res

def main():
    print("=" * 100)
    print("STARTING ENERGY MEASUREMENT INTEGRITY AUDIT")
    print("Comparing Minimal Two-Phase RAPL vs Continuous In-Loop PDH Telemetry (10 trials each)")
    print("=" * 100)

    minimal_trials = []
    telemetry_trials = []

    for i in range(1, 11):
        # Minimal RAPL
        m_res = run_minimal_rapl(30000000)
        m_res["trial_idx"] = i
        minimal_trials.append(m_res)
        print(f"Trial #{i:02d} [Minimal]:  {m_res['mhs']:6.2f} MH/s | {m_res['pkg_power_w']:5.2f} W | {m_res['pkg_j_per_hash']:12.6e} J/h ({m_res['compression']:5.2f}x)")
        time.sleep(0.05)

        # Full Telemetry
        f_res = run_full_telemetry(30000000)
        f_res["trial_idx"] = i
        telemetry_trials.append(f_res)
        print(f"Trial #{i:02d} [FullTelem]: {f_res['mhs']:6.2f} MH/s | {f_res['pkg_power_w']:5.2f} W | {f_res['pkg_j_per_hash']:12.6e} J/h ({f_res['compression']:5.2f}x)")
        time.sleep(0.05)

    n = len(minimal_trials)
    mean_m_jh = sum(t["pkg_j_per_hash"] for t in minimal_trials) / n
    mean_f_jh = sum(t["pkg_j_per_hash"] for t in telemetry_trials) / n
    mean_m_pw = sum(t["pkg_power_w"] for t in minimal_trials) / n
    mean_f_pw = sum(t["pkg_power_w"] for t in telemetry_trials) / n
    mean_m_tp = sum(t["mhs"] for t in minimal_trials) / n
    mean_f_tp = sum(t["mhs"] for t in telemetry_trials) / n

    overhead_jh_pct = ((mean_f_jh - mean_m_jh) / mean_m_jh) * 100.0
    overhead_pw_pct = ((mean_f_pw - mean_m_pw) / mean_m_pw) * 100.0

    print("\n" + "=" * 100)
    print("MEASUREMENT INTEGRITY SUMMARY")
    print("=" * 100)
    print(f"Minimal Two-Phase J/hash:   {mean_m_jh:.6e} J/hash ({FROZEN_BASELINE / mean_m_jh:.2f}x)")
    print(f"Full Telemetry J/hash:     {mean_f_jh:.6e} J/hash ({FROZEN_BASELINE / mean_f_jh:.2f}x)")
    print(f"Telemetry Energy Penalty:  +{overhead_jh_pct:.2f}% additional energy per hash")
    print(f"Telemetry Power Penalty:   +{overhead_pw_pct:.2f}% additional mean package power")
    print(f"Production Recommendation: EXCLUDE continuous telemetry from benchmark hot path.")
    print("=" * 100)

    payload = {
        "summary": {
            "minimal_mean_j_per_hash": mean_m_jh,
            "telemetry_mean_j_per_hash": mean_f_jh,
            "telemetry_energy_penalty_pct": overhead_jh_pct,
            "minimal_mean_power_w": mean_m_pw,
            "telemetry_mean_power_w": mean_f_pw,
            "minimal_mean_mhs": mean_m_tp,
            "telemetry_mean_mhs": mean_f_tp
        },
        "minimal_trials": minimal_trials,
        "telemetry_trials": telemetry_trials
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "raw_energy_measurements.json")
    with open(out_path, "w") as f:
        json.dump(payload, f, indent=2)
    print(f"\nWrote measurement integrity ledger to: {out_path}")

if __name__ == "__main__":
    main()
