"""
PHASE 4 + PHASE 6: Interleaved 30-trial final validation.
Phase 3 Pareto winner: EO 4E-MT (impl 31) at 64.76x median.
This script runs Phase 4 (10-trial A/B overhead) then Phase 6 (30-trial final).
All raw counters stored. No trial discarded.
"""

import os, sys, time, json, math, ctypes
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.bridge import (
    EngineBridge,
    IMPL_STAGE10_SHANI_MASM_2WAY_MTE,
    IMPL_STAGE10_SHANI_ENERGY_OPT_MTE,
)

FROZEN_BASELINE = 1.405988e-5
THRESHOLD_100X  = 1.405988e-7

bridge = EngineBridge()
HDR = b'\x01' + b'\x00'*67 + b'\x29\x00\x00\x00' + b'\xab\x00\x00\x00'

ctypes.windll.kernel32.SetPriorityClass(
    ctypes.windll.kernel32.GetCurrentProcess(), 0x00000080)

# PDH setup
pdh = ctypes.windll.pdh
h_query = ctypes.c_void_p()
pdh.PdhOpenQueryW(None, 0, ctypes.byref(h_query))

class PDH_RAW_COUNTER(ctypes.Structure):
    _fields_ = [("CStatus", ctypes.c_uint32), ("TimeStamp", ctypes.c_uint64),
                ("FirstValue", ctypes.c_int64), ("SecondValue", ctypes.c_int64),
                ("MultiCounterData", ctypes.c_uint32)]

ctrs = {}
for name, path in [('pkg', r'\Energy Meter(rapl_package0_pkg)\Energy'),
                    ('pp0', r'\Energy Meter(rapl_package0_pp0)\Energy')]:
    hc = ctypes.c_void_p()
    if pdh.PdhAddEnglishCounterW(h_query, path, 0, ctypes.byref(hc)) == 0:
        ctrs[name] = hc

pdh.PdhCollectQueryData(h_query)

def read_raw(key):
    if key not in ctrs: return 0
    r = PDH_RAW_COUNTER()
    vt = ctypes.c_uint32()
    if pdh.PdhGetRawCounterValue(ctrs[key], ctypes.byref(vt), ctypes.byref(r)) == 0:
        return r.FirstValue
    return 0

def measure(impl_id, N):
    pdh.PdhCollectQueryData(h_query)
    pkg0 = read_raw('pkg'); pp0_0 = read_raw('pp0')
    t0 = time.perf_counter()
    bridge.execute_batch(impl_id, HDR, 0, N)
    t1 = time.perf_counter()
    pdh.PdhCollectQueryData(h_query)
    pkg1 = read_raw('pkg'); pp0_1 = read_raw('pp0')
    el = t1 - t0
    dpkg = pkg1 - pkg0
    if dpkg < 0: dpkg += 1<<63
    dpp0 = pp0_1 - pp0_0
    if dpp0 < 0: dpp0 += 1<<63
    pj = dpkg * 3.6e-9; p0j = dpp0 * 3.6e-9
    jh = pj / N
    return {
        'elapsed': el, 'N': N,
        'pkg_j': pj, 'pp0_j': p0j,
        'pkg_w': pj/el, 'pp0_w': p0j/el, 'uncore_w': max(0, pj-p0j)/el,
        'j_hash': jh, 'mhs': (N/el)/1e6,
        'compression': FROZEN_BASELINE/jh if jh > 0 else 0,
        'raw_pkg0': pkg0, 'raw_pkg1': pkg1, 'raw_pp0_0': pp0_0, 'raw_pp0_1': pp0_1,
    }

def stats(vals):
    n = len(vals)
    mean = sum(vals)/n
    s = sorted(vals)
    med = s[n//2] if n%2 else (s[n//2-1]+s[n//2])/2.0
    var = sum((x-mean)**2 for x in vals)/max(1, n-1)
    std = math.sqrt(var)
    ci = 1.96*std/math.sqrt(n)
    return {'n':n,'mean':mean,'median':med,'std':std,
            'cv_pct':std/mean*100 if mean else 0,
            'min':min(vals),'max':max(vals),
            'ci95_lo':mean-ci,'ci95_hi':mean+ci}

N2 = 200_000_000
N5 = 500_000_000

def warmup():
    bridge.execute_batch(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, HDR, 0, 20_000_000)
    time.sleep(0.5)

warmup()

# ---- PHASE 4 ----
print("=" * 70)
print("PHASE 4: A/B overhead test (N=200M, 10 interleaved pairs)")
print("  Control: 4E-MT MASM 2-way  |  Candidate: EO 4E-MT")
print("=" * 70)
p4c = []; p4e = []
for t in range(10):
    rc = measure(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, N2)
    time.sleep(0.15)
    re = measure(IMPL_STAGE10_SHANI_ENERGY_OPT_MTE, N2)
    time.sleep(0.15)
    p4c.append(rc); p4e.append(re)
    print(f"  P{t+1:02d} Ctrl: {rc['j_hash']:.6e} ({rc['compression']:.2f}x) | "
          f"EO:   {re['j_hash']:.6e} ({re['compression']:.2f}x)")

p4cs = stats([r['j_hash'] for r in p4c])
p4es = stats([r['j_hash'] for r in p4e])
delta = (p4cs['median'] - p4es['median']) / p4cs['median'] * 100.0
print(f"\n  Phase 4 Control median: {p4cs['median']:.6e} ({FROZEN_BASELINE/p4cs['median']:.2f}x) CV={p4cs['cv_pct']:.1f}%")
print(f"  Phase 4 EO median:      {p4es['median']:.6e} ({FROZEN_BASELINE/p4es['median']:.2f}x) CV={p4es['cv_pct']:.1f}%")
print(f"  Delta: {delta:+.2f}% {'(EO better)' if delta>0 else '(Control better)'}")

# ---- PHASE 6 ----
print("\n" + "=" * 70)
print("PHASE 6: 30-trial INTERLEAVED final validation (N=500M)")
print("  Frozen baseline: 1.405988e-5 J/hash")
print("  100x threshold:  1.405988e-7 J/hash")
print("=" * 70)

warmup()
ctrl30 = []; eo30 = []
for t in range(30):
    rc = measure(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, N5)
    time.sleep(0.2)
    re = measure(IMPL_STAGE10_SHANI_ENERGY_OPT_MTE, N5)
    time.sleep(0.2)
    ctrl30.append(rc); eo30.append(re)
    print(f"  T{t+1:02d} Ctrl: {rc['j_hash']:.6e} ({rc['compression']:.2f}x) | "
          f"EO:   {re['j_hash']:.6e} ({re['compression']:.2f}x)")

cs = stats([r['j_hash'] for r in ctrl30])
es = stats([r['j_hash'] for r in eo30])
above_100x_c = sum(1 for r in ctrl30 if r['compression'] >= 100.0)
above_100x_e = sum(1 for r in eo30  if r['compression'] >= 100.0)

print(f"\n{'='*70}")
print(f"PHASE 6 FINAL RESULTS")
print(f"{'='*70}")
print(f"  Frozen baseline:          1.405988e-05 J/hash")
print(f"  100x threshold:           {THRESHOLD_100X:.6e} J/hash")
print(f"  Control 30-trial median:  {cs['median']:.6e} ({FROZEN_BASELINE/cs['median']:.3f}x) CV={cs['cv_pct']:.2f}%")
print(f"  EO 30-trial median:       {es['median']:.6e} ({FROZEN_BASELINE/es['median']:.3f}x) CV={es['cv_pct']:.2f}%")
print(f"  EO 30-trial mean:         {es['mean']:.6e} ({FROZEN_BASELINE/es['mean']:.3f}x)")
print(f"  EO 30-trial min:          {es['min']:.6e} ({FROZEN_BASELINE/es['min']:.3f}x)")
print(f"  EO 30-trial max:          {es['max']:.6e} ({FROZEN_BASELINE/es['max']:.3f}x)")
print(f"  EO 95% CI:                [{es['ci95_lo']:.6e}, {es['ci95_hi']:.6e}]")
print(f"  Control trials >=100x:    {above_100x_c}/30")
print(f"  EO trials >=100x:         {above_100x_e}/30")
print(f"  EO vs Control delta:      {(cs['median']-es['median'])/cs['median']*100:+.2f}%")

if es['median'] <= THRESHOLD_100X:
    verdict = "VERIFIED_100X_REPRODUCIBLE"
elif above_100x_e >= 15:
    gap = es['median'] / THRESHOLD_100X - 1.0
    verdict = f"PARTIAL_100X ({above_100x_e}/30 trials >=100x; median gap {gap*100:.1f}%)"
else:
    gap = es['median'] / THRESHOLD_100X - 1.0
    verdict = f"NOT_100X (median gap {gap*100:.1f}% above threshold; {above_100x_e}/30 trials >=100x)"
print(f"  Verdict: {verdict}")

# Save
out_dir = r'd:\crypto2\FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\results'
os.makedirs(out_dir, exist_ok=True)
out = {
    'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"),
    'frozen_baseline_j': FROZEN_BASELINE,
    'target_100x_j': THRESHOLD_100X,
    'phase3_pareto_winner': 'EO 4E-MT (impl 31)',
    'phase3_eo_mte_median_j': 2.170950e-07,
    'phase3_eo_mte_compression': FROZEN_BASELINE / 2.170950e-07,
    'phase4': {'control_stats': p4cs, 'eo_stats': p4es, 'delta_pct': delta,
               'control_trials': p4c, 'eo_trials': p4e},
    'phase6': {
        'N_per_trial': N5,
        'control_stats': cs, 'eo_stats': es,
        'above_100x_control': above_100x_c, 'above_100x_eo': above_100x_e,
        'verdict': verdict,
        'control_trials': ctrl30, 'eo_trials': eo30,
    }
}
with open(os.path.join(out_dir, 'energy_opt_30trial.json'), 'w') as f:
    json.dump(out, f, indent=2, default=str)
print(f"\nResults saved: {os.path.join(out_dir, 'energy_opt_30trial.json')}")
