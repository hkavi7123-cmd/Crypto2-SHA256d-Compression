"""
PHASE 3 POWER SWEEP: Operating-point grid across throttle states.
Documents: measured throttle effect on J/hash (actual, not estimated).
"""

import os, sys, time, json, math, ctypes, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.bridge import EngineBridge, IMPL_STAGE10_SHANI_MASM_2WAY_MTE
from measurement.rapl_sensor import HardwareRAPLSensor

FROZEN_BASELINE = 1.405988e-5
bridge = EngineBridge()
rapl = HardwareRAPLSensor()
HDR = b'\x01' + b'\x00'*67 + b'\x29\x00\x00\x00' + b'\xab\x00\x00\x00'

ctypes.windll.kernel32.SetPriorityClass(
    ctypes.windll.kernel32.GetCurrentProcess(), 0x00000080)

def set_throttle(pct):
    subprocess.run(['powercfg','/setacvalueindex','SCHEME_CURRENT','SUB_PROCESSOR','PROCTHROTTLEMAX',str(pct)], capture_output=True)
    subprocess.run(['powercfg','/setactive','SCHEME_CURRENT'], capture_output=True)
    time.sleep(1.0)

def stats(vals):
    n = len(vals)
    mean = sum(vals)/n
    s = sorted(vals)
    med = s[n//2] if n%2 else (s[n//2-1]+s[n//2])/2.0
    return {'mean': mean, 'median': med, 'min': min(vals), 'max': max(vals)}

results = []
try:
    for pct in [100, 95, 90, 80, 70]:
        set_throttle(pct)
        # warmup
        bridge.execute_batch(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, HDR, 0, 10_000_000)
        time.sleep(0.3)

        trl_j = []
        trl_w = []
        trl_m = []
        N = 200_000_000
        for t in range(10):
            raw0, raw1, elapsed, joules = rapl.measure_window(
                bridge.execute_batch, IMPL_STAGE10_SHANI_MASM_2WAY_MTE, HDR, 0, N)
            j_hash = joules / N
            trl_j.append(j_hash)
            trl_w.append(joules / elapsed)
            trl_m.append((N / elapsed) / 1e6)
            time.sleep(0.2)

        js = stats(trl_j)
        row = {
            'throttle_pct': pct,
            'median_j_hash': js['median'],
            'compression': FROZEN_BASELINE / js['median'],
            'median_w': stats(trl_w)['median'],
            'median_mhs': stats(trl_m)['median'],
            'j_stats': js,
        }
        results.append(row)
        print(f"Throttle {pct}%: {js['median']:.6e} J/hash | {row['compression']:.2f}x | "
              f"{row['median_w']:.2f}W | {row['median_mhs']:.2f} MH/s")
finally:
    set_throttle(100)

results.sort(key=lambda x: x['median_j_hash'])
print(f"\nBest operating point: throttle={results[0]['throttle_pct']}% → {results[0]['compression']:.2f}x")

out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results', 'power_sweep_results.json')
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, 'w') as f:
    json.dump({'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"), 'results': results}, f, indent=2, default=str)
print(f"Saved: {out}")
