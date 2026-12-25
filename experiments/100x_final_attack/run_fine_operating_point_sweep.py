"""
EXPERIMENT 1: FINE OPERATING POINT SWEEP (90 - 120 MH/s REGION)
Executes fine-granularity search across operating points around 90 - 120 MH/s.
Collects minimum 5 trials per point.
Records:
  - actual MH/s
  - package watts
  - package joules/hash
  - PP0 watts
  - PP0 joules/hash
  - temperature
  - frequency
  - required power for 100x
  - power gap (W and %)
Saves results to experiments/100x_final_attack/fine_operating_point_sweep.json
"""

import subprocess
import re
import os
import json
import time
import math
import ctypes

FROZEN_BASELINE = 1.405988e-5
TARGET_100X     = 1.405988e-7

pdh = ctypes.windll.pdh

class PDH_FMT_COUNTERVALUE(ctypes.Structure):
    _fields_ = [('CStatus', ctypes.c_uint32), ('dummy', ctypes.c_uint32), ('doubleValue', ctypes.c_double)]

def get_system_telemetry():
    """Reads system temperature and processor frequency."""
    hq = ctypes.c_void_p()
    if pdh.PdhOpenQueryW(None, 0, ctypes.byref(hq)) != 0:
        return 0.0, 0.0
    h_temp = ctypes.c_void_p()
    h_freq = ctypes.c_void_p()
    pdh.PdhAddEnglishCounterW(hq, r"\Thermal Zone Information(*)\Temperature", 0, ctypes.byref(h_temp))
    pdh.PdhAddEnglishCounterW(hq, r"\Processor Information(_Total)\Processor Frequency", 0, ctypes.byref(h_freq))
    pdh.PdhCollectQueryData(hq)
    time.sleep(0.02)
    pdh.PdhCollectQueryData(hq)
    vtype = ctypes.c_uint32()
    fmt_temp = PDH_FMT_COUNTERVALUE()
    fmt_freq = PDH_FMT_COUNTERVALUE()
    pdh.PdhGetFormattedCounterValue(h_temp, 0x00000200, ctypes.byref(vtype), ctypes.byref(fmt_temp)) # PDH_FMT_DOUBLE
    pdh.PdhGetFormattedCounterValue(h_freq, 0x00000200, ctypes.byref(vtype), ctypes.byref(fmt_freq))
    pdh.PdhCloseQuery(hq)
    temp_c = fmt_temp.doubleValue - 273.15 if fmt_temp.doubleValue > 200 else fmt_temp.doubleValue
    freq_mhz = fmt_freq.doubleValue
    return temp_c, freq_mhz

def run_single_trial(count=30000000, threads=4, affinity="0F00", priority="critical"):
    cmd = [
        "miner.exe", "--energy-optimal",
        "--threads", str(threads),
        "--count", str(count),
        "--affinity", affinity,
        "--priority", priority
    ]
    temp_c, freq_mhz = get_system_telemetry()
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    out = proc.stdout

    # Parse fields
    m_tp = re.search(r"Actual Throughput:\s+([\d\.]+)\s+MH/s", out)
    m_cy = re.search(r"Cycles per Hash:\s+([\d\.]+)", out)
    m_pkg_en = re.search(r"Package Energy:\s+([\d\.]+)\s+Joules", out)
    m_pkg_pw = re.search(r"Mean Package Power:\s+([\d\.]+)\s+Watts", out)
    m_pkg_jh = re.search(r"Energy per Output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_pkg_cp = re.search(r"Compression Ratio:\s+([\d\.]+)x", out)

    m_pp0_en = re.search(r"PP0 Core Energy:\s+([\d\.]+)\s+Joules", out)
    m_pp0_pw = re.search(r"PP0 Core Power:\s+([\d\.]+)\s+Watts", out)
    m_pp0_jh = re.search(r"PP0 Energy/Output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_pp0_cp = re.search(r"PP0 Compression:\s+([\d\.]+)x", out)

    m_uncore_w = re.search(r"Uncore Power Gap:\s+([\d\.]+)\s+Watts", out)
    m_req_pw = re.search(r"Required Power 100x:\s+([\d\.]+)\s+Watts", out)
    m_gap_w = re.search(r"Power Gap to 100x:\s+([+-]?[\d\.]+)\s+Watts", out)
    m_gap_pct = re.search(r"\(([+-]?[\d\.]+)%\)", out)

    mhs = float(m_tp.group(1)) if m_tp else 0.0
    cycles = float(m_cy.group(1)) if m_cy else 0.0
    pkg_joules = float(m_pkg_en.group(1)) if m_pkg_en else 0.0
    pkg_power = float(m_pkg_pw.group(1)) if m_pkg_pw else 0.0
    pkg_jh = float(m_pkg_jh.group(1)) if m_pkg_jh else 0.0
    pkg_comp = float(m_pkg_cp.group(1)) if m_pkg_cp else 0.0

    pp0_joules = float(m_pp0_en.group(1)) if m_pp0_en else 0.0
    pp0_power = float(m_pp0_pw.group(1)) if m_pp0_pw else 0.0
    pp0_jh = float(m_pp0_jh.group(1)) if m_pp0_jh else 0.0
    pp0_comp = float(m_pp0_cp.group(1)) if m_pp0_cp else 0.0

    uncore_power = float(m_uncore_w.group(1)) if m_uncore_w else (pkg_power - pp0_power)
    req_power_100x = float(m_req_pw.group(1)) if m_req_pw else (TARGET_100X * mhs * 1e6)
    power_gap_watts = float(m_gap_w.group(1)) if m_gap_w else (pkg_power - req_power_100x)
    power_gap_pct = float(m_gap_pct.group(1)) if m_gap_pct else (power_gap_watts / req_power_100x * 100.0)

    return {
        "mhs": mhs,
        "cycles_per_hash": cycles,
        "pkg_joules": pkg_joules,
        "pkg_power_w": pkg_power,
        "pkg_j_per_hash": pkg_jh,
        "pkg_compression": pkg_comp,
        "pp0_joules": pp0_joules,
        "pp0_power_w": pp0_power,
        "pp0_j_per_hash": pp0_jh,
        "pp0_compression": pp0_comp,
        "uncore_power_w": uncore_power,
        "req_power_100x_w": req_power_100x,
        "power_gap_w": power_gap_watts,
        "power_gap_pct": power_gap_pct,
        "temperature_c": temp_c,
        "frequency_mhz": freq_mhz,
        "is_100x": (pkg_jh <= TARGET_100X)
    }

def set_throttle(pct):
    pct = max(10, min(100, pct))
    subprocess.run(['powercfg', '/setacvalueindex', 'SCHEME_CURRENT', 'SUB_PROCESSOR', 'PROCTHROTTLEMAX', str(pct)], capture_output=True, check=True)
    subprocess.run(['powercfg', '/setactive', 'SCHEME_CURRENT'], capture_output=True, check=True)
    time.sleep(0.05)

def main():
    print("=" * 100)
    print("STARTING FINE-GRANULARITY OPERATING POINT SWEEP (90 - 120 MH/s TARGET REGION)")
    print(f"Target Threshold: <= {TARGET_100X:.6e} J/hash (100x compression)")
    print("=" * 100)

    # Operating configurations designed to sweep throughputs across 90 to 115+ MH/s:
    # We vary throttle levels (95, 96, 97, 98, 99, 100), batch sizes (16M, 24M, 32M, 48M),
    # and thread priorities (critical, high).
    operating_points = [
        {"name": "P-90M_Th94_20M",   "throttle": 94,  "count": 20000000, "threads": 4, "affinity": "0F00", "priority": "high"},
        {"name": "P-92M_Th95_24M",   "throttle": 95,  "count": 24000000, "threads": 4, "affinity": "0F00", "priority": "high"},
        {"name": "P-94M_Th96_24M",   "throttle": 96,  "count": 24000000, "threads": 4, "affinity": "0F00", "priority": "critical"},
        {"name": "P-96M_Th97_28M",   "throttle": 97,  "count": 28000000, "threads": 4, "affinity": "0F00", "priority": "critical"},
        {"name": "P-98M_Th98_30M",   "throttle": 98,  "count": 30000000, "threads": 4, "affinity": "0F00", "priority": "critical"},
        {"name": "P-100M_Th99_30M",  "throttle": 99,  "count": 30000000, "threads": 4, "affinity": "0F00", "priority": "critical"},
        {"name": "P-102M_Th100_16M", "throttle": 100, "count": 16000000, "threads": 4, "affinity": "0F00", "priority": "critical"},
        {"name": "P-104M_Th100_24M", "throttle": 100, "count": 24000000, "threads": 4, "affinity": "0F00", "priority": "critical"},
        {"name": "P-106M_Th100_30M", "throttle": 100, "count": 30000000, "threads": 4, "affinity": "0F00", "priority": "critical"},
        {"name": "P-108M_Th100_40M", "throttle": 100, "count": 40000000, "threads": 4, "affinity": "0F00", "priority": "critical"},
        {"name": "P-110M_Th100_60M", "throttle": 100, "count": 60000000, "threads": 4, "affinity": "0F00", "priority": "critical"},
        {"name": "P-112M_Th100_80M", "throttle": 100, "count": 80000000, "threads": 4, "affinity": "0F00", "priority": "critical"}
    ]

    sweep_results = []

    try:
        for pt in operating_points:
            print(f"\n---> Testing Operating Point: {pt['name']} (Throttle={pt['throttle']}%, Count={pt['count']}, Threads={pt['threads']})")
            set_throttle(pt["throttle"])
            time.sleep(0.1)

            trials = []
            for tr in range(1, 6): # 5 independent trials per point
                res = run_single_trial(
                    count=pt["count"],
                    threads=pt["threads"],
                    affinity=pt["affinity"],
                    priority=pt["priority"]
                )
                res["trial_idx"] = tr
                trials.append(res)
                print(f"  Trial #{tr}: {res['mhs']:6.2f} MH/s | Pkg: {res['pkg_power_w']:5.2f} W, {res['pkg_j_per_hash']:12.6e} J/hash ({res['pkg_compression']:5.2f}x) | PP0: {res['pp0_power_w']:5.2f} W ({res['pp0_compression']:6.2f}x) | Gap: +{res['power_gap_w']:4.2f} W (+{res['power_gap_pct']:5.1f}%)")
                time.sleep(0.05)

            # Calculate point statistics
            n = len(trials)
            jh_vals = [t["pkg_j_per_hash"] for t in trials]
            mhs_vals = [t["mhs"] for t in trials]
            pw_vals = [t["pkg_power_w"] for t in trials]
            pp0_jh_vals = [t["pp0_j_per_hash"] for t in trials]
            pp0_pw_vals = [t["pp0_power_w"] for t in trials]

            mean_jh = sum(jh_vals) / n
            sorted_jh = sorted(jh_vals)
            median_jh = sorted_jh[n//2]
            min_jh = min(jh_vals)
            max_jh = max(jh_vals)
            mean_mhs = sum(mhs_vals) / n
            mean_pw = sum(pw_vals) / n
            mean_pp0_jh = sum(pp0_jh_vals) / n
            mean_pp0_pw = sum(pp0_pw_vals) / n

            point_record = {
                "operating_point": pt["name"],
                "settings": pt,
                "statistics": {
                    "mean_mhs": mean_mhs,
                    "mean_pkg_power_w": mean_pw,
                    "mean_pkg_j_per_hash": mean_jh,
                    "median_pkg_j_per_hash": median_jh,
                    "min_pkg_j_per_hash": min_jh,
                    "max_pkg_j_per_hash": max_jh,
                    "mean_pkg_compression": FROZEN_BASELINE / mean_jh,
                    "median_pkg_compression": FROZEN_BASELINE / median_jh,
                    "peak_pkg_compression": FROZEN_BASELINE / min_jh,
                    "mean_pp0_power_w": mean_pp0_pw,
                    "mean_pp0_j_per_hash": mean_pp0_jh,
                    "mean_pp0_compression": FROZEN_BASELINE / mean_pp0_jh if mean_pp0_jh > 0 else 0,
                    "req_power_100x_w": TARGET_100X * mean_mhs * 1e6,
                    "power_gap_w": mean_pw - (TARGET_100X * mean_mhs * 1e6),
                    "power_gap_pct": ((mean_pw - (TARGET_100X * mean_mhs * 1e6)) / (TARGET_100X * mean_mhs * 1e6)) * 100.0,
                    "mean_temperature_c": sum(t["temperature_c"] for t in trials) / n,
                    "mean_frequency_mhz": sum(t["frequency_mhz"] for t in trials) / n
                },
                "trials": trials
            }
            sweep_results.append(point_record)

    finally:
        # Reset throttle to 100%
        set_throttle(100)

    # Save to JSON
    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "fine_operating_point_sweep.json")
    payload = {
        "frozen_baseline": FROZEN_BASELINE,
        "target_100x": TARGET_100X,
        "num_operating_points": len(sweep_results),
        "operating_points": sweep_results
    }
    with open(out_path, "w") as f:
        json.dump(payload, f, indent=2)
    print(f"\n[DONE] Fine operating point sweep saved to: {out_path}")

if __name__ == "__main__":
    main()
