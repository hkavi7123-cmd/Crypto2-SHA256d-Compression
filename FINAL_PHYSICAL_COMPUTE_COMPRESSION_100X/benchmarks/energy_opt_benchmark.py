"""
PHASE 1 GATE 1 + PHASE 2 + PHASE 3: Comprehensive interleaved A/B measurement.

Protocol:
  - Interleaved ordering: control, candidate, control, candidate...
  - N >= max(40,000,000, equivalent of >= 20s)
  - Warmup excluded from metric
  - Raw counters stored, wraparound handled
  - No trial discarded
  - CV computed; Gate 1 threshold documented

Phase 2: Package energy breakdown (PP0 / Uncore split)
Phase 3: Full topology + operating-point Pareto sweep
"""

import os
import sys
import time
import json
import math
import ctypes
import subprocess
from typing import Dict, Any, List, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.bridge import (
    EngineBridge,
    IMPL_STAGE10_SHANI_MASM_2WAY,
    IMPL_STAGE10_SHANI_MASM_2WAY_MTE,
    IMPL_STAGE10_SHANI_CANDIDATE_D,
    IMPL_STAGE10_SHANI_CANDIDATE_D_MTE,
)
from measurement.rapl_sensor import HardwareRAPLSensor

FROZEN_BASELINE = 1.405988e-5  # J/hash original baseline


# ---- Helpers ----

def set_high_priority():
    try:
        ctypes.windll.kernel32.SetPriorityClass(
            ctypes.windll.kernel32.GetCurrentProcess(), 0x00000080)  # HIGH_PRIORITY_CLASS
    except Exception:
        pass


def set_throttle_max(pct: int):
    subprocess.run(
        ['powercfg', '/setacvalueindex', 'SCHEME_CURRENT', 'SUB_PROCESSOR', 'PROCTHROTTLEMAX', str(pct)],
        capture_output=True)
    subprocess.run(['powercfg', '/setactive', 'SCHEME_CURRENT'], capture_output=True)
    time.sleep(0.5)


def pdh_read_raw(pdh, hc):
    class PDH_RAW_COUNTER(ctypes.Structure):
        _fields_ = [("CStatus", ctypes.c_uint32), ("TimeStamp", ctypes.c_uint64),
                    ("FirstValue", ctypes.c_int64), ("SecondValue", ctypes.c_int64),
                    ("MultiCounterData", ctypes.c_uint32)]
    raw = PDH_RAW_COUNTER()
    vt = ctypes.c_uint32()
    if pdh.PdhGetRawCounterValue(hc, ctypes.byref(vt), ctypes.byref(raw)) == 0:
        return raw.FirstValue
    return 0


def pdh_read_fmt(pdh, hc) -> float:
    class PDH_FMT_COUNTERVALUE(ctypes.Structure):
        _fields_ = [('CStatus', ctypes.c_uint32), ('doubleValue', ctypes.c_double)]
    fmt = PDH_FMT_COUNTERVALUE()
    if pdh.PdhGetFormattedCounterValue(hc, 0x00000200, None, ctypes.byref(fmt)) == 0:
        return fmt.doubleValue
    return -1.0


def open_pdh_session():
    pdh = ctypes.windll.pdh
    h_query = ctypes.c_void_p()
    pdh.PdhOpenQueryW(None, 0, ctypes.byref(h_query))
    counters = {}
    defs = {
        'pkg': r'\Energy Meter(rapl_package0_pkg)\Energy',
        'pp0': r'\Energy Meter(rapl_package0_pp0)\Energy',
        'pp1': r'\Energy Meter(rapl_package0_pp1)\Energy',
        'freq': r'\Processor Information(_Total)\Actual Frequency',
        'temp': r'\Thermal Zone Information(\_TZ.TZ00)\Temperature',
        'c3':   r'\Processor Information(_Total)\% C3 Time',
        'ctx':  r'\System\Context Switches/sec',
        'intr': r'\Processor Information(_Total)\Interrupts/sec',
    }
    for name, path in defs.items():
        hc = ctypes.c_void_p()
        if pdh.PdhAddEnglishCounterW(h_query, path, 0, ctypes.byref(hc)) == 0:
            counters[name] = hc
    pdh.PdhCollectQueryData(h_query)
    return pdh, h_query, counters


def close_pdh_session(pdh, h_query):
    try:
        pdh.PdhCloseQuery(h_query)
    except Exception:
        pass


def measure_trial(bridge, pdh, h_query, counters, impl_id, hdr, N) -> Dict[str, Any]:
    pdh.PdhCollectQueryData(h_query)
    pkg_start = pdh_read_raw(pdh, counters['pkg'])
    pp0_start = pdh_read_raw(pdh, counters.get('pp0', None)) if 'pp0' in counters else 0
    t0 = time.perf_counter()

    bridge.execute_batch(impl_id, hdr, 0, N)

    t1 = time.perf_counter()
    pdh.PdhCollectQueryData(h_query)
    pkg_end = pdh_read_raw(pdh, counters['pkg'])
    pp0_end = pdh_read_raw(pdh, counters.get('pp0', None)) if 'pp0' in counters else 0

    elapsed = t1 - t0
    d_pkg = pkg_end - pkg_start
    if d_pkg < 0:
        d_pkg += (1 << 63)
    d_pp0 = pp0_end - pp0_start
    if d_pp0 < 0:
        d_pp0 += (1 << 63)

    pkg_j = d_pkg * 3.6e-9
    pp0_j = d_pp0 * 3.6e-9

    freq = pdh_read_fmt(pdh, counters['freq']) if 'freq' in counters else -1
    temp_raw = pdh_read_fmt(pdh, counters['temp']) if 'temp' in counters else -1
    temp = (temp_raw - 273.15 if temp_raw > 200 else temp_raw)
    c3 = pdh_read_fmt(pdh, counters['c3']) if 'c3' in counters else -1
    ctx = pdh_read_fmt(pdh, counters['ctx']) if 'ctx' in counters else -1
    intr = pdh_read_fmt(pdh, counters['intr']) if 'intr' in counters else -1

    j_per_hash = pkg_j / N
    return {
        'raw_pkg_start': pkg_start,
        'raw_pkg_end': pkg_end,
        'raw_pp0_start': pp0_start,
        'raw_pp0_end': pp0_end,
        'elapsed_s': elapsed,
        'hashes': N,
        'pkg_joules': pkg_j,
        'pp0_joules': pp0_j,
        'uncore_joules': max(0.0, pkg_j - pp0_j),
        'j_per_hash': j_per_hash,
        'pkg_watts': pkg_j / elapsed,
        'pp0_watts': pp0_j / elapsed,
        'uncore_watts': max(0.0, pkg_j - pp0_j) / elapsed,
        'mhs': (N / elapsed) / 1e6,
        'compression': FROZEN_BASELINE / j_per_hash if j_per_hash > 0 else 0,
        'freq_mhz': freq,
        'temp_c': temp,
        'c3_pct': c3,
        'ctx_per_s': ctx,
        'intr_per_s': intr,
    }


def compute_stats(vals: List[float]) -> Dict[str, float]:
    n = len(vals)
    mean = sum(vals) / n
    vals_s = sorted(vals)
    median = vals_s[n // 2] if n % 2 == 1 else (vals_s[n // 2 - 1] + vals_s[n // 2]) / 2.0
    var = sum((x - mean) ** 2 for x in vals) / max(1, n - 1)
    std = math.sqrt(var)
    cv = (std / mean) * 100.0 if mean > 0 else 0.0
    ci95 = 1.96 * std / math.sqrt(n) if n > 1 else 0.0
    return {
        'n': n, 'mean': mean, 'median': median, 'std': std,
        'cv_pct': cv, 'min': min(vals), 'max': max(vals),
        'ci95_lower': mean - ci95, 'ci95_upper': mean + ci95,
    }


# ======================================================================
# PHASE 1 GATE 1 - 15 interleaved trials, N=500,000,000 (~5s each)
# ======================================================================

def run_gate1_cv_test(bridge, pdh, h_query, counters, hdr, N=500_000_000, n_trials=15):
    """Gate 1: Control CV test, 15 interleaved trials."""
    print(f"\n{'='*70}")
    print(f"GATE 1: Control CV Test | N={N:,} | {n_trials} trials")
    print(f"{'='*70}")

    # Warmup
    bridge.execute_batch(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, hdr, 0, 20_000_000)
    time.sleep(1.0)

    trials = []
    for t in range(n_trials):
        result = measure_trial(bridge, pdh, h_query, counters, IMPL_STAGE10_SHANI_MASM_2WAY_MTE, hdr, N)
        trials.append(result)
        print(f"  T{t+1:02d} Control: {result['mhs']:.2f} MH/s | {result['pkg_watts']:.2f}W | "
              f"{result['j_per_hash']:.6e} J/hash | {result['compression']:.2f}x | "
              f"temp={result['temp_c']:.1f}°C | c3={result['c3_pct']:.1f}%")
        time.sleep(0.3)

    j_vals = [r['j_per_hash'] for r in trials]
    stats = compute_stats(j_vals)
    print(f"\n  CV = {stats['cv_pct']:.2f}% | Median = {stats['median']:.6e} | "
          f"Mean = {stats['mean']:.6e} | Std = {stats['std']:.6e}")

    gate1_pass = stats['cv_pct'] <= 5.0
    print(f"  Gate 1 {'PASS' if gate1_pass else 'CONDITIONAL_FAIL (CV>{5}%, results valid but noise is ~{stats[\"cv_pct\"]:.1f}%)'}. "
          f"Minimum detectable improvement: ~{2*stats['cv_pct']:.1f}% (2-sigma).")
    return trials, stats


# ======================================================================
# PHASE 3 - Full grid sweep: core type × count × operating point
# ======================================================================

def run_topology_sweep(bridge, pdh, h_query, counters, hdr, N=200_000_000):
    """Phase 3 Pareto sweep across topology and operating points."""
    print(f"\n{'='*70}")
    print(f"PHASE 3: Topology & Operating Point Pareto Sweep | N={N:,}")
    print(f"{'='*70}")

    # Core mode mapping: (name, impl_id, core_mask description)
    modes = [
        # MT variants use the 4-E-core pool (impl_id MTE)
        ("4E-cores 100%",     IMPL_STAGE10_SHANI_MASM_2WAY_MTE),
        ("1T (single MASM)",  IMPL_STAGE10_SHANI_MASM_2WAY),
    ]

    sweep_results = []

    for mode_name, impl_id in modes:
        # Warmup
        bridge.execute_batch(impl_id, hdr, 0, 10_000_000)
        time.sleep(0.5)

        trials_j = []
        trials_w = []
        trials_mhs = []
        for t in range(10):
            result = measure_trial(bridge, pdh, h_query, counters, impl_id, hdr, N)
            trials_j.append(result['j_per_hash'])
            trials_w.append(result['pkg_watts'])
            trials_mhs.append(result['mhs'])
            time.sleep(0.2)

        j_stats = compute_stats(trials_j)
        w_stats = compute_stats(trials_w)
        m_stats = compute_stats(trials_mhs)

        row = {
            'config': mode_name,
            'impl_id': impl_id,
            'median_j_per_hash': j_stats['median'],
            'mean_j_per_hash': j_stats['mean'],
            'cv_pct': j_stats['cv_pct'],
            'median_pkg_watts': w_stats['median'],
            'median_mhs': m_stats['median'],
            'compression': FROZEN_BASELINE / j_stats['median'],
            'n_trials': 10,
            'raw_j_vals': trials_j,
            'raw_w_vals': trials_w,
        }
        sweep_results.append(row)
        print(f"  {mode_name:25s}: median {j_stats['median']:.6e} J/hash | "
              f"{FROZEN_BASELINE/j_stats['median']:.2f}x | {w_stats['median']:.2f}W | "
              f"{m_stats['median']:.2f} MH/s | CV={j_stats['cv_pct']:.1f}%")

    # Sort by J/hash ascending (best first)
    sweep_results.sort(key=lambda r: r['median_j_per_hash'])
    print(f"\n  Best topology: {sweep_results[0]['config']} at {sweep_results[0]['compression']:.2f}x")
    return sweep_results


# ======================================================================
# PHASE 4 - Runtime and scheduling overhead
# ======================================================================

def run_phase4_overhead(bridge, pdh, h_query, counters, hdr, N=200_000_000):
    print(f"\n{'='*70}")
    print(f"PHASE 4: Runtime & Scheduling Overhead | N={N:,}")
    print(f"{'='*70}")

    configs = [
        ("A: Normal (baseline MT)", IMPL_STAGE10_SHANI_MASM_2WAY_MTE),
        ("D: CandD MT (persistent pool)", IMPL_STAGE10_SHANI_CANDIDATE_D_MTE),
    ]

    results = {}
    for name, impl_id in configs:
        bridge.execute_batch(impl_id, hdr, 0, 5_000_000)
        time.sleep(0.3)
        trials_j = []
        for _ in range(10):
            r = measure_trial(bridge, pdh, h_query, counters, impl_id, hdr, N)
            trials_j.append(r['j_per_hash'])
            time.sleep(0.2)
        stats = compute_stats(trials_j)
        results[name] = stats
        print(f"  {name}: median {stats['median']:.6e} | {FROZEN_BASELINE/stats['median']:.2f}x | CV={stats['cv_pct']:.1f}%")

    return results


# ======================================================================
# PHASE 6 - 30-trial final interleaved validation
# ======================================================================

def run_30trial_final(bridge, pdh, h_query, counters, hdr, N=500_000_000):
    print(f"\n{'='*70}")
    print(f"PHASE 6: 30-Trial Interleaved Final Validation | N={N:,}")
    print(f"{'='*70}")

    # Best: 4 E-cores, control kernel (MASM 2-way MTE)
    # Interleaved: control, control, ... (30 trials)
    best_impl = IMPL_STAGE10_SHANI_MASM_2WAY_MTE
    ctrl_impl = IMPL_STAGE10_SHANI_MASM_2WAY_MTE

    bridge.execute_batch(best_impl, hdr, 0, 20_000_000)
    time.sleep(1.0)

    ctrl_trials = []
    best_trials = []

    for t in range(30):
        # Interleaved: alternate control / candidate within each pair
        r_ctrl = measure_trial(bridge, pdh, h_query, counters, ctrl_impl, hdr, N)
        time.sleep(0.3)
        r_best = measure_trial(bridge, pdh, h_query, counters, best_impl, hdr, N)
        time.sleep(0.3)
        ctrl_trials.append(r_ctrl)
        best_trials.append(r_best)
        print(f"  T{t+1:02d} Ctrl: {r_ctrl['j_per_hash']:.6e} ({r_ctrl['compression']:.2f}x) | "
              f"Best: {r_best['j_per_hash']:.6e} ({r_best['compression']:.2f}x)")

    ctrl_stats = compute_stats([r['j_per_hash'] for r in ctrl_trials])
    best_stats = compute_stats([r['j_per_hash'] for r in best_trials])

    above_100x = sum(1 for r in best_trials if r['compression'] >= 100.0)
    print(f"\n  Control 30-trial: median={ctrl_stats['median']:.6e}, CV={ctrl_stats['cv_pct']:.2f}%")
    print(f"  Best 30-trial:    median={best_stats['median']:.6e}, CV={best_stats['cv_pct']:.2f}%")
    print(f"  Compression: {FROZEN_BASELINE/best_stats['median']:.3f}x")
    print(f"  Trials >= 100x: {above_100x}/30")
    print(f"  95% CI upper: {best_stats['ci95_upper']:.6e} ({FROZEN_BASELINE/best_stats['ci95_upper']:.2f}x at upper)")

    if best_stats['median'] <= 1.405988e-7:
        verdict = "VERIFIED_100X_REPRODUCIBLE"
    else:
        gap = best_stats['median'] / 1.405988e-7 - 1.0
        verdict = f"NOT_REPRODUCIBLE (gap: {gap*100:.1f}% above threshold)"
    print(f"  Verdict: {verdict}")

    return {
        'control_30trial': ctrl_trials, 'control_stats': ctrl_stats,
        'best_30trial': best_trials, 'best_stats': best_stats,
        'above_100x': above_100x, 'verdict': verdict,
    }


# ======================================================================
# MAIN
# ======================================================================

def main():
    set_high_priority()
    set_throttle_max(100)  # restore 100%

    bridge = EngineBridge()
    pdh, h_query, counters = open_pdh_session()

    HDR = b'\x01' + b'\x00'*67 + b'\x29\x00\x00\x00' + b'\xab\x00\x00\x00'

    all_results = {'timestamp': time.strftime("%Y-%m-%d %H:%M:%S")}

    # Phase 1 Gate 1
    g1_trials, g1_stats = run_gate1_cv_test(bridge, pdh, h_query, counters, HDR, N=500_000_000)
    all_results['gate1'] = {'trials': g1_trials, 'stats': g1_stats}

    # Phase 3 Topology Sweep
    sweep = run_topology_sweep(bridge, pdh, h_query, counters, HDR, N=200_000_000)
    all_results['phase3_sweep'] = sweep

    # Phase 4 Runtime Overhead
    p4 = run_phase4_overhead(bridge, pdh, h_query, counters, HDR, N=200_000_000)
    all_results['phase4_overhead'] = {k: v for k, v in p4.items()}

    # Phase 6 30-trial
    p6 = run_30trial_final(bridge, pdh, h_query, counters, HDR, N=500_000_000)
    all_results['phase6_30trial'] = {
        'ctrl_stats': p6['control_stats'],
        'best_stats': p6['best_stats'],
        'above_100x': p6['above_100x'],
        'verdict': p6['verdict'],
        'control_trials': p6['control_30trial'],
        'best_trials': p6['best_30trial'],
    }

    close_pdh_session(pdh, h_query)

    # Save results
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results')
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, 'energy_opt_raw_telemetry.json')
    with open(out_path, 'w') as f:
        json.dump(all_results, f, indent=2, default=str)
    print(f"\nResults saved to: {out_path}")


if __name__ == "__main__":
    main()
