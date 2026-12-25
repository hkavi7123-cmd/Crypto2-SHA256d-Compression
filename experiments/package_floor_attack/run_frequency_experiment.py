"""
EXPERIMENT: FREQUENCY & PERFORMANCE-STATE MATRIX
Tests the physical relationship between:
  - Processor Throttle Percentage (50% to 100%)
  - Operating Frequency (MHz)
  - PP0 Core Power
  - Non-PP0 Uncore Power
  - Throughput (MH/s)
  - PKG & PP0 Joules/hash
Saves to experiments/package_floor_attack/frequency_matrix.json
"""

import subprocess
import re
import os
import json
import time
import ctypes

FROZEN_BASELINE = 1.405988e-5
TARGET_100X     = 1.405988e-7

pdh = ctypes.windll.pdh

class PDH_FMT_COUNTERVALUE(ctypes.Structure):
    _fields_ = [('CStatus', ctypes.c_uint32), ('dummy', ctypes.c_uint32), ('doubleValue', ctypes.c_double)]

def get_frequency_mhz():
    hq = ctypes.c_void_p()
    if pdh.PdhOpenQueryW(None, 0, ctypes.byref(hq)) != 0:
        return 0.0
    h_freq = ctypes.c_void_p()
    pdh.PdhAddEnglishCounterW(hq, r"\Processor Information(_Total)\Processor Frequency", 0, ctypes.byref(h_freq))
    pdh.PdhCollectQueryData(hq)
    time.sleep(0.01)
    pdh.PdhCollectQueryData(hq)
    vtype = ctypes.c_uint32()
    fmt_freq = PDH_FMT_COUNTERVALUE()
    pdh.PdhGetFormattedCounterValue(h_freq, 0x00000200, ctypes.byref(vtype), ctypes.byref(fmt_freq))
    pdh.PdhCloseQuery(hq)
    return fmt_freq.doubleValue

def set_throttle(pct):
    pct = max(10, min(100, pct))
    subprocess.run(['powercfg', '/setacvalueindex', 'SCHEME_CURRENT', 'SUB_PROCESSOR', 'PROCTHROTTLEMAX', str(pct)], capture_output=True, check=True)
    subprocess.run(['powercfg', '/setactive', 'SCHEME_CURRENT'], capture_output=True, check=True)
    time.sleep(0.05)

def run_single_trial(count=30000000, threads=4, affinity="0F00", priority="critical"):
    cmd = [
        "miner.exe", "--energy-optimal",
        "--threads", str(threads),
        "--count", str(count),
        "--affinity", affinity,
        "--priority", priority
    ]
    freq = get_frequency_mhz()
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
        "frequency_mhz": freq,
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
    print("STARTING FREQUENCY & PERFORMANCE-STATE MATRIX EXPERIMENT")
    print("Sweeping PROCTHROTTLEMAX: 50%, 60%, 70%, 75%, 80%, 85%, 90%, 95%, 98%, 100%")
    print("=" * 100)

    throttle_levels = [50, 60, 70, 75, 80, 85, 90, 95, 98, 100]
    records = []

    try:
        for th in throttle_levels:
            print(f"\n---> Testing Throttle Level: {th}% (Count=30M, Threads=4, Mask=0x0F00)...")
            set_throttle(th)
            time.sleep(0.1)

            trials = []
            for tr in range(1, 4):
                res = run_single_trial(count=30000000, threads=4, affinity="0F00", priority="critical")
                res["trial_idx"] = tr
                trials.append(res)
                print(f"  Trial #{tr}: Freq: {res['frequency_mhz']:.0f} MHz | {res['mhs']:6.2f} MH/s | PKG: {res['pkg_power_w']:5.2f} W, {res['pkg_j_per_hash']:12.6e} J/h ({res['pkg_compression']:5.2f}x) | PP0: {res['pp0_power_w']:5.2f} W ({res['pp0_compression']:6.2f}x) | (PKG-PP0): {res['non_pp0_power_w']:4.2f} W")
                time.sleep(0.05)

            n = len(trials)
            mean_freq = sum(t["frequency_mhz"] for t in trials) / n
            mean_mhs = sum(t["mhs"] for t in trials) / n
            mean_pkg_pw = sum(t["pkg_power_w"] for t in trials) / n
            mean_pp0_pw = sum(t["pp0_power_w"] for t in trials) / n
            mean_non_pp0_pw = sum(t["non_pp0_power_w"] for t in trials) / n
            mean_pkg_jh = sum(t["pkg_j_per_hash"] for t in trials) / n
            mean_pp0_jh = sum(t["pp0_j_per_hash"] for t in trials) / n
            mean_non_pp0_jh = sum(t["non_pp0_j_per_hash"] for t in trials) / n

            rec = {
                "throttle_pct": th,
                "summary": {
                    "mean_frequency_mhz": mean_freq,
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

    finally:
        set_throttle(100)

    out_payload = {
        "frozen_baseline": FROZEN_BASELINE,
        "target_100x": TARGET_100X,
        "throttle_matrix": records
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "frequency_matrix.json")
    with open(out_path, "w") as f:
        json.dump(out_payload, f, indent=2)
    print(f"\n[DONE] Saved frequency matrix to: {out_path}")

if __name__ == "__main__":
    main()
