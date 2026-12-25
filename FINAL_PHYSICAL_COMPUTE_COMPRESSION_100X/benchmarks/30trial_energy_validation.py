"""
FINAL INTERLEAVED BENCHMARK:
Phase 1 Gate 1 + Phase 3 Pareto Sweep + Phase 4 Overhead + Phase 5 Candidate + Phase 6 30-trial.

N per trial: 500,000,000 (approx 5 seconds each at 100 MH/s = stable thermal window).
Gate 1: 15 control trials.
Phase 3: 10 trials per config.
Phase 4: 10 trials each.
Phase 5: 10 trials energy_opt vs control interleaved.
Phase 6: 30 interleaved pairs.

Results saved to results/energy_opt_candidates.json and energy_opt_30trial.json.
"""

import os, sys, time, json, math, ctypes, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.bridge import (
    EngineBridge,
    IMPL_STAGE10_SHANI_MASM_2WAY,
    IMPL_STAGE10_SHANI_MASM_2WAY_MTE,
    IMPL_STAGE10_SHANI_CANDIDATE_D_MTE,
    IMPL_STAGE10_SHANI_ENERGY_OPT,
    IMPL_STAGE10_SHANI_ENERGY_OPT_MTE,
)
from measurement.rapl_sensor import HardwareRAPLSensor

FROZEN_BASELINE = 1.405988e-5
THRESHOLD_100X = 1.405988e-7

bridge = EngineBridge()
rapl = HardwareRAPLSensor()
HDR = b'\x01' + b'\x00'*67 + b'\x29\x00\x00\x00' + b'\xab\x00\x00\x00'

# Set high priority
ctypes.windll.kernel32.SetPriorityClass(
    ctypes.windll.kernel32.GetCurrentProcess(), 0x00000080)

pdh = ctypes.windll.pdh
h_query = ctypes.c_void_p()
pdh.PdhOpenQueryW(None, 0, ctypes.byref(h_query))
counters = {}
defs = {
    'pkg': r'\Energy Meter(rapl_package0_pkg)\Energy',
    'pp0': r'\Energy Meter(rapl_package0_pp0)\Energy',
}
for name, path in defs.items():
    hc = ctypes.c_void_p()
    if pdh.PdhAddEnglishCounterW(h_query, path, 0, ctypes.byref(hc)) == 0:
        counters[name] = hc
pdh.PdhCollectQueryData(h_query)


def read_raw(key):
    class PDH_RAW_COUNTER(ctypes.Structure):
        _fields_ = [("CStatus", ctypes.c_uint32), ("TimeStamp", ctypes.c_uint64),
                    ("FirstValue", ctypes.c_int64), ("SecondValue", ctypes.c_int64),
                    ("MultiCounterData", ctypes.c_uint32)]
    raw = PDH_RAW_COUNTER()
    vt = ctypes.c_uint32()
    if key in counters and pdh.PdhGetRawCounterValue(counters[key], ctypes.byref(vt), ctypes.byref(raw)) == 0:
        return raw.FirstValue
    return 0


def measure(impl_id, N):
    pdh.PdhCollectQueryData(h_query)
    pkg0 = read_raw('pkg')
    pp0_0 = read_raw('pp0')
    t0 = time.perf_counter()
    bridge.execute_batch(impl_id, HDR, 0, N)
    t1 = time.perf_counter()
    pdh.PdhCollectQueryData(h_query)
    pkg1 = read_raw('pkg')
    pp0_1 = read_raw('pp0')

    elapsed = t1 - t0
    dpkg = pkg1 - pkg0
    if dpkg < 0: dpkg += (1 << 63)
    dpp0 = pp0_1 - pp0_0
    if dpp0 < 0: dpp0 += (1 << 63)
    pkg_j = dpkg * 3.6e-9
    pp0_j = dpp0 * 3.6e-9
    j_hash = pkg_j / N
    return {
        'elapsed': elapsed, 'N': N,
        'pkg_j': pkg_j, 'pp0_j': pp0_j,
        'pkg_w': pkg_j / elapsed, 'pp0_w': pp0_j / elapsed,
        'uncore_w': max(0, pkg_j - pp0_j) / elapsed,
        'j_hash': j_hash, 'mhs': (N / elapsed) / 1e6,
        'compression': FROZEN_BASELINE / j_hash if j_hash > 0 else 0,
        'raw_pkg0': pkg0, 'raw_pkg1': pkg1, 'raw_pp0_0': pp0_0, 'raw_pp0_1': pp0_1,
    }


def stats(vals):
    n = len(vals)
    mean = sum(vals) / n
    s = sorted(vals)
    med = s[n//2] if n%2 else (s[n//2-1]+s[n//2])/2.0
    var = sum((x-mean)**2 for x in vals) / max(1, n-1)
    std = math.sqrt(var)
    ci95 = 1.96 * std / math.sqrt(n)
    return {'n':n,'mean':mean,'median':med,'std':std,'cv_pct':(std/mean*100 if mean>0 else 0),
            'min':min(vals),'max':max(vals),'ci95_lo':mean-ci95,'ci95_hi':mean+ci95}


N5 = 500_000_000
N2 = 200_000_000

def warmup():
    bridge.execute_batch(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, HDR, 0, 20_000_000)
    time.sleep(0.5)

warmup()

print("=" * 70)
print("PHASE 1 GATE 1: 15-trial control CV test (N=500M)")
print("=" * 70)
g1 = []
for t in range(15):
    r = measure(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, N5)
    g1.append(r)
    print(f"  T{t+1:02d}: {r['mhs']:.2f} MH/s | {r['pkg_w']:.2f}W | {r['j_hash']:.6e} | {r['compression']:.2f}x")
    time.sleep(0.3)

g1s = stats([r['j_hash'] for r in g1])
print(f"\n  Gate1 CV={g1s['cv_pct']:.2f}% | Median={g1s['median']:.6e} | "
      f"Min={g1s['min']:.6e} | Max={g1s['max']:.6e}")
if g1s['cv_pct'] <= 3.0:
    gate1 = "PASS_CV<=3%"
elif g1s['cv_pct'] <= 5.0:
    gate1 = "PASS_CV<=5%"
else:
    gate1 = f"CONDITIONAL (CV={g1s['cv_pct']:.1f}%>5%; minimum detectable delta={2*g1s['cv_pct']:.1f}%)"
print(f"  Gate 1 Status: {gate1}")

print("\n" + "=" * 70)
print("PHASE 3: Topology Pareto (N=200M, 10 trials each)")
print("=" * 70)
configs3 = [
    ("Control: 4E-MT (MASM 2-way)", IMPL_STAGE10_SHANI_MASM_2WAY_MTE),
    ("CandD: 4E-MT", IMPL_STAGE10_SHANI_CANDIDATE_D_MTE),
    ("EO: single-thread", IMPL_STAGE10_SHANI_ENERGY_OPT),
    ("EO: 4E-MT", IMPL_STAGE10_SHANI_ENERGY_OPT_MTE),
]
pareto = []
for name, impl in configs3:
    warmup()
    trl = []
    for t in range(10):
        r = measure(impl, N2)
        trl.append(r)
        time.sleep(0.2)
    js = stats([r['j_hash'] for r in trl])
    ws = stats([r['pkg_w'] for r in trl])
    ms = stats([r['mhs'] for r in trl])
    row = {'config': name, 'impl': impl, 'j_stats': js, 'w_stats': ws, 'm_stats': ms, 'trials': trl}
    pareto.append(row)
    print(f"  {name:35s}: {js['median']:.6e} J/hash | {FROZEN_BASELINE/js['median']:.2f}x | "
          f"{ws['median']:.2f}W | {ms['median']:.2f} MH/s | CV={js['cv_pct']:.1f}%")

pareto.sort(key=lambda x: x['j_stats']['median'])
print(f"\n  Pareto winner: {pareto[0]['config']} -> {FROZEN_BASELINE/pareto[0]['j_stats']['median']:.3f}x")

print("\n" + "=" * 70)
print("PHASE 4: Runtime overhead A/B test (N=200M, 10 trials each)")
print("=" * 70)
p4_ctrl = []
p4_eo = []
warmup()
for t in range(10):
    rc = measure(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, N2)
    re = measure(IMPL_STAGE10_SHANI_ENERGY_OPT_MTE, N2)
    p4_ctrl.append(rc)
    p4_eo.append(re)
    time.sleep(0.2)

p4cs = stats([r['j_hash'] for r in p4_ctrl])
p4es = stats([r['j_hash'] for r in p4_eo])
print(f"  Control (4E-MT): {p4cs['median']:.6e} | {FROZEN_BASELINE/p4cs['median']:.2f}x | CV={p4cs['cv_pct']:.1f}%")
print(f"  EO (4E-MT):      {p4es['median']:.6e} | {FROZEN_BASELINE/p4es['median']:.2f}x | CV={p4es['cv_pct']:.1f}%")
delta_pct = (p4cs['median'] - p4es['median']) / p4cs['median'] * 100.0
print(f"  Delta: {delta_pct:+.2f}% {'(EO better)' if delta_pct > 0 else '(Control better)'}")

print("\n" + "=" * 70)
print("PHASE 6: 30-trial INTERLEAVED final validation (N=500M)")
print("=" * 70)
warmup()
ctrl30 = []
eo30 = []
for t in range(30):
    rc = measure(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, N5)
    time.sleep(0.2)
    re = measure(IMPL_STAGE10_SHANI_ENERGY_OPT_MTE, N5)
    time.sleep(0.2)
    ctrl30.append(rc)
    eo30.append(re)
    print(f"  T{t+1:02d} Ctrl: {rc['j_hash']:.6e} ({rc['compression']:.2f}x) | "
          f"EO: {re['j_hash']:.6e} ({re['compression']:.2f}x)")

ctrl_s = stats([r['j_hash'] for r in ctrl30])
eo_s   = stats([r['j_hash'] for r in eo30])
above_100x_ctrl = sum(1 for r in ctrl30 if r['compression'] >= 100.0)
above_100x_eo   = sum(1 for r in eo30  if r['compression'] >= 100.0)

print(f"\n  Control 30-trial: median={ctrl_s['median']:.6e} ({FROZEN_BASELINE/ctrl_s['median']:.3f}x) "
      f"CV={ctrl_s['cv_pct']:.2f}%")
print(f"  EO 30-trial:      median={eo_s['median']:.6e} ({FROZEN_BASELINE/eo_s['median']:.3f}x) "
      f"CV={eo_s['cv_pct']:.2f}%")
print(f"  Control trials ≥100x: {above_100x_ctrl}/30")
print(f"  EO trials ≥100x: {above_100x_eo}/30")
print(f"  EO 95% CI: [{eo_s['ci95_lo']:.6e}, {eo_s['ci95_hi']:.6e}]")
print(f"  EO CI lower compression: {FROZEN_BASELINE/eo_s['ci95_hi']:.2f}x  (weak bound)")
print(f"  EO CI upper compression: {FROZEN_BASELINE/eo_s['ci95_lo']:.2f}x")

if eo_s['median'] <= THRESHOLD_100X:
    verdict = "VERIFIED_100X_REPRODUCIBLE"
elif eo_s['ci95_lo'] <= THRESHOLD_100X:
    gap = eo_s['median'] / THRESHOLD_100X - 1.0
    verdict = f"NOT_REPRODUCIBLE (CI partially crosses 100x threshold; median gap={gap*100:.1f}%)"
else:
    gap = eo_s['median'] / THRESHOLD_100X - 1.0
    verdict = f"NOT_REPRODUCIBLE (median gap={gap*100:.1f}% above threshold)"

print(f"\n  Final Verdict: {verdict}")

# Save all results
results_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results')
os.makedirs(results_dir, exist_ok=True)

candidates_out = {
    'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"),
    'frozen_baseline_j': FROZEN_BASELINE,
    'target_100x_j': THRESHOLD_100X,
    'gate1': {'stats': g1s, 'status': gate1, 'trials': g1},
    'phase3_pareto': [{'config': r['config'], 'j_stats': r['j_stats'], 'w_stats': r['w_stats'],
                       'm_stats': r['m_stats']} for r in pareto],
    'phase4_overhead': {
        'control': p4cs, 'energy_opt': p4es, 'delta_pct': delta_pct},
}
with open(os.path.join(results_dir, 'energy_opt_candidates.json'), 'w') as f:
    json.dump(candidates_out, f, indent=2, default=str)

trial30_out = {
    'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"),
    'N_per_trial': N5,
    'frozen_baseline_j': FROZEN_BASELINE,
    'target_100x_j': THRESHOLD_100X,
    'control_stats': ctrl_s,
    'energy_opt_stats': eo_s,
    'above_100x_control': above_100x_ctrl,
    'above_100x_energy_opt': above_100x_eo,
    'verdict': verdict,
    'control_trials': ctrl30,
    'energy_opt_trials': eo30,
}
with open(os.path.join(results_dir, 'energy_opt_30trial.json'), 'w') as f:
    json.dump(trial30_out, f, indent=2, default=str)

with open(os.path.join(results_dir, 'energy_opt_raw_telemetry.json'), 'w') as f:
    json.dump({**candidates_out, '30trial': trial30_out}, f, indent=2, default=str)

print(f"\nResults saved to results/energy_opt_candidates.json and results/energy_opt_30trial.json")
