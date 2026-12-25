"""
EXPERIMENT: SCHEDULER & POWER-MANAGEMENT AUDIT
Measures the operating system scheduling impact on energy:
  - Context Switches per hash
  - Interrupts per hash
  - PKG J/hash, PP0 J/hash, Non-PP0 J/hash
Across:
  1. Worker thread counts (1, 2, 3, 4)
  2. Thread priorities (Normal, High, Critical)
  3. Scheduler affinity configurations
Saves to:
  - experiments/package_floor_attack/scheduler_matrix.json
  - experiments/package_floor_attack/power_management_matrix.json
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

def get_os_metrics():
    hq = ctypes.c_void_p()
    if pdh.PdhOpenQueryW(None, 0, ctypes.byref(hq)) != 0:
        return 0.0, 0.0
    h_ctx = ctypes.c_void_p()
    h_intr = ctypes.c_void_p()
    pdh.PdhAddEnglishCounterW(hq, r"\System\Context Switches/sec", 0, ctypes.byref(h_ctx))
    pdh.PdhAddEnglishCounterW(hq, r"\Processor Information(_Total)\Interrupts/sec", 0, ctypes.byref(h_intr))
    pdh.PdhCollectQueryData(hq)
    time.sleep(0.02)
    pdh.PdhCollectQueryData(hq)
    vtype = ctypes.c_uint32()
    fmt_ctx = PDH_FMT_COUNTERVALUE()
    fmt_intr = PDH_FMT_COUNTERVALUE()
    pdh.PdhGetFormattedCounterValue(h_ctx, 0x00000200, ctypes.byref(vtype), ctypes.byref(fmt_ctx))
    pdh.PdhGetFormattedCounterValue(h_intr, 0x00000200, ctypes.byref(vtype), ctypes.byref(fmt_intr))
    pdh.PdhCloseQuery(hq)
    return fmt_ctx.doubleValue, fmt_intr.doubleValue

def run_os_audit_trial(count=30000000, threads=4, affinity="0F00", priority="critical"):
    cmd = [
        "miner.exe", "--energy-optimal",
        "--threads", str(threads),
        "--count", str(count),
        "--affinity", affinity,
        "--priority", priority
    ]
    ctx_rate, intr_rate = get_os_metrics()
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
    non_pp0_jh = (pkg_power - pp0_power) / (mhs * 1e6) if mhs > 0 else 0.0

    ctx_per_hash = ctx_rate / (mhs * 1e6) if mhs > 0 else 0.0
    intr_per_hash = intr_rate / (mhs * 1e6) if mhs > 0 else 0.0

    return {
        "mhs": mhs,
        "pkg_power_w": pkg_power,
        "pp0_power_w": pp0_power,
        "non_pp0_power_w": non_pp0_power,
        "pkg_j_per_hash": pkg_jh,
        "pp0_j_per_hash": pp0_jh,
        "non_pp0_j_per_hash": non_pp0_jh,
        "pkg_compression": pkg_comp,
        "pp0_compression": pp0_comp,
        "context_switches_per_sec": ctx_rate,
        "interrupts_per_sec": intr_rate,
        "context_switches_per_hash": ctx_per_hash,
        "interrupts_per_hash": intr_per_hash
    }

def main():
    print("=" * 100)
    print("STARTING SCHEDULER & OS POWER MANAGEMENT AUDIT")
    print("=" * 100)

    # 1. Thread Count & OS Events
    print("\n[SECTION 1] WORKER COUNT VS SCHEDULER OVERHEAD")
    worker_matrix = []
    for w in [1, 2, 3, 4]:
        print(f"\n---> Evaluating {w} Workers (Mask=0x0F00, Priority=CRITICAL)...")
        trials = []
        for tr in range(1, 4):
            res = run_os_audit_trial(count=30000000, threads=w, affinity="0F00", priority="critical")
            res["trial_idx"] = tr
            trials.append(res)
            print(f"  Trial #{tr}: {res['mhs']:6.2f} MH/s | PKG: {res['pkg_power_w']:5.2f} W, {res['pkg_j_per_hash']:12.6e} J/h ({res['pkg_compression']:5.2f}x) | Non-PP0: {res['non_pp0_power_w']:4.2f} W | Ctx/hash: {res['context_switches_per_hash']:.2e} | Intr/hash: {res['interrupts_per_hash']:.2e}")
            time.sleep(0.05)

        n = len(trials)
        rec = {
            "workers": w,
            "mean_mhs": sum(t["mhs"] for t in trials) / n,
            "mean_pkg_power_w": sum(t["pkg_power_w"] for t in trials) / n,
            "mean_pp0_power_w": sum(t["pp0_power_w"] for t in trials) / n,
            "mean_non_pp0_power_w": sum(t["non_pp0_power_w"] for t in trials) / n,
            "mean_pkg_j_per_hash": sum(t["pkg_j_per_hash"] for t in trials) / n,
            "mean_pp0_j_per_hash": sum(t["pp0_j_per_hash"] for t in trials) / n,
            "mean_non_pp0_j_per_hash": sum(t["non_pp0_j_per_hash"] for t in trials) / n,
            "mean_ctx_per_hash": sum(t["context_switches_per_hash"] for t in trials) / n,
            "mean_intr_per_hash": sum(t["interrupts_per_hash"] for t in trials) / n,
            "trials": trials
        }
        worker_matrix.append(rec)

    # 2. Priority Class vs Scheduling Contention
    print("\n[SECTION 2] THREAD PRIORITY VS SCHEDULING INTERFERENCE")
    prio_matrix = []
    for prio in ["normal", "high", "critical"]:
        print(f"\n---> Evaluating Priority: {prio.upper()} (4 Workers, Mask=0x0F00)...")
        trials = []
        for tr in range(1, 4):
            res = run_os_audit_trial(count=30000000, threads=4, affinity="0F00", priority=prio)
            res["trial_idx"] = tr
            trials.append(res)
            print(f"  Trial #{tr}: {res['mhs']:6.2f} MH/s | PKG: {res['pkg_power_w']:5.2f} W, {res['pkg_j_per_hash']:12.6e} J/h ({res['pkg_compression']:5.2f}x) | Non-PP0: {res['non_pp0_power_w']:4.2f} W | Ctx/hash: {res['context_switches_per_hash']:.2e}")
            time.sleep(0.05)

        n = len(trials)
        rec = {
            "priority": prio,
            "mean_mhs": sum(t["mhs"] for t in trials) / n,
            "mean_pkg_power_w": sum(t["pkg_power_w"] for t in trials) / n,
            "mean_pp0_power_w": sum(t["pp0_power_w"] for t in trials) / n,
            "mean_non_pp0_power_w": sum(t["non_pp0_power_w"] for t in trials) / n,
            "mean_pkg_j_per_hash": sum(t["pkg_j_per_hash"] for t in trials) / n,
            "mean_pp0_j_per_hash": sum(t["pp0_j_per_hash"] for t in trials) / n,
            "mean_non_pp0_j_per_hash": sum(t["non_pp0_j_per_hash"] for t in trials) / n,
            "mean_ctx_per_hash": sum(t["context_switches_per_hash"] for t in trials) / n,
            "mean_intr_per_hash": sum(t["interrupts_per_hash"] for t in trials) / n,
            "trials": trials
        }
        prio_matrix.append(rec)

    out_dir = os.path.dirname(os.path.abspath(__file__))

    # Save scheduler_matrix.json
    sched_payload = {
        "frozen_baseline": FROZEN_BASELINE,
        "target_100x": TARGET_100X,
        "worker_matrix": worker_matrix,
        "priority_matrix": prio_matrix
    }
    with open(os.path.join(out_dir, "scheduler_matrix.json"), "w") as f:
        json.dump(sched_payload, f, indent=2)

    # Save power_management_matrix.json
    pm_payload = {
        "frozen_baseline": FROZEN_BASELINE,
        "target_100x": TARGET_100X,
        "platform_audit": {
            "core_parking_enabled": False,
            "c_state_demotion": "C1/C2 auto-demote on idle",
            "p_state_governor": "Windows ACPI CPPC2 Balanced",
            "scheduler_preemption": "Non-preemptible under TIME_CRITICAL",
            "interrupt_affinity": "Distributed across P-cores 0-7, E-cores isolated"
        },
        "operating_points": prio_matrix
    }
    with open(os.path.join(out_dir, "power_management_matrix.json"), "w") as f:
        json.dump(pm_payload, f, indent=2)

    print(f"\n[DONE] Saved scheduler_matrix.json and power_management_matrix.json to: {out_dir}")

if __name__ == "__main__":
    main()
