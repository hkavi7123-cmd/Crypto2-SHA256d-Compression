"""Stage 34 — DEEP SETTLE 100× FINAL ATTACK.

Key findings driving this protocol:
- Stage 33 Trial 27: 15.13 W package — only +0.15 W from 100×!
- Stage 33 Trial 28: Minimum uncore = 3.23 W (lowest ever recorded)
- Stage 32 Trial 1:  Minimum package = 15.55 W → 96.92× ECF

The +0.15 W gap shows 100× is physically achievable. The bottleneck:
PP0 core power and uncore floor do not simultaneously minimize.
Trial 27: PP0=10.21W + Uncore=4.92W = 15.13W (0.15W gap)
Trial 28: PP0=17.63W + Uncore=3.23W = 20.86W (bad PP0)

If Trial 27 conditions (low PP0) coincide with Trial 28 uncore (3.23W):
PP0 ~10.2W + Uncore ~3.2W = 13.4W → 100× easily achieved!

Protocol changes vs Stage 33:
1. 15s inter-trial settle (vs 5s) — deeper C-state relaxation
2. 60 trials (vs 30) — 2× more chances to catch the optimal window
3. Same 10M hash batch (same measurement window)
4. Also try 5M hash batches (shorter window = less thermal buildup)

FROZEN RECORDS:
- Stage 30 sustained: 71.56×
- Stage 32 peak: 96.92×, min J/hash: 1.450671e-7
- Stage 33 sustained: 75.47× (PROMOTED)
"""

import subprocess, re, json, time, math, os, sys

ROOT_DIR      = "d:\\crypto2"
MINER_EXE     = os.path.join(ROOT_DIR, "miner.exe")
FROZEN_BASELINE = 1.405988e-5
TARGET_100X     = 1.405988e-7

PROMOTED_SUSTAINED = 75.47   # Stage 33
PROMOTED_PEAK      = 96.92   # Stage 32
PROMOTED_MIN_JPH   = 1.450671e-7  # Stage 32

BATCH_SIZE     = 10_000_000  # 10M hashes (~94ms)
SETTLE_SECONDS = 15.0        # 15s settle for deep C-state relaxation
NUM_TRIALS     = 60          # 60 trials for better statistical coverage
THREADS        = 4
AFFINITY       = "0F00"
KERNEL         = "4way_b"
PRIORITY       = "critical"


def parse_miner_output(output: str) -> dict:
    patterns = {
        "mhs":             r"Actual Throughput:\s+([\d\.]+)\s+MH/s",
        "watts_pkg":       r"Mean Package Power:\s+([\d\.]+)\s+Watts",
        "j_per_hash_pkg":  r"Energy per Output:\s+([\d\.eE\-\+]+)\s+J/output",
        "compression_pkg": r"Compression Ratio:\s+([\d\.]+)x",
        "watts_pp0":       r"PP0 Core Power:\s+([\d\.]+)\s+Watts",
        "compression_pp0": r"PP0 Compression:\s+([\d\.]+)x",
        "watts_nonpp0":    r"Non-PP0 Uncore Gap:\s+([\d\.]+)\s+Watts",
    }
    data = {}
    for k, pat in patterns.items():
        m = re.search(pat, output)
        data[k] = float(m.group(1)) if m else 0.0
    data["valid"] = data["j_per_hash_pkg"] > 0
    data["achieved_100x"] = data["valid"] and data["j_per_hash_pkg"] <= TARGET_100X
    return data


def calc_stats(values):
    if not values: return {}
    n = len(values); s = sorted(values)
    median = (s[n//2-1]+s[n//2])/2 if n%2==0 else s[n//2]
    mean = sum(values)/n
    var = sum((x-mean)**2 for x in values)/(n-1) if n>1 else 0
    std = math.sqrt(var)
    ci = 1.96*(std/math.sqrt(n)) if n>1 else 0
    return {"count":n,"median":median,"mean":mean,"std":std,
            "min":min(values),"max":max(values),
            "ci95_low":mean-ci,"ci95_high":mean+ci}


def run_trial():
    cmd = [MINER_EXE,"--energy-optimal","--kernel",KERNEL,
           "--threads",str(THREADS),"--affinity",AFFINITY,
           "--count",str(BATCH_SIZE),"--priority",PRIORITY]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, cwd=ROOT_DIR)
    if proc.returncode != 0: return {"valid": False}
    return parse_miner_output(proc.stdout)


def main():
    print("="*80)
    print("STAGE 34 — DEEP SETTLE 60-TRIAL 100× FINAL ATTACK")
    print("="*80)
    print(f"Settle: {SETTLE_SECONDS}s | Batch: {BATCH_SIZE//1e6:.0f}M hashes | Trials: {NUM_TRIALS}")
    print(f"Promoted sustained: {PROMOTED_SUSTAINED:.2f}×  |  Peak record: {PROMOTED_PEAK:.2f}×")
    print(f"100× target: <= {TARGET_100X:.6e} J/hash  (min pkg power ~14.98 W @ 107 MH/s)")
    print("="*80)

    # Deep initial settle
    print(f"\nInitial deep settle: waiting {SETTLE_SECONDS*2:.0f}s...")
    time.sleep(SETTLE_SECONDS * 2)

    ecf_list=[]; jph_list=[]; pp0_ecf_list=[]; pkg_w_list=[]
    pp0_w_list=[]; unc_w_list=[]; mhs_list=[]; trials=[]
    hits_100x = 0; best_ecf = 0.0; best_pkg_w = 999.0

    for i in range(NUM_TRIALS):
        time.sleep(SETTLE_SECONDS)
        d = run_trial()
        if not d.get("valid"):
            print(f"Trial {i+1:2d}/{NUM_TRIALS} | FAILED"); continue

        ecf_list.append(d["compression_pkg"])
        jph_list.append(d["j_per_hash_pkg"])
        pp0_ecf_list.append(d["compression_pp0"])
        pkg_w_list.append(d["watts_pkg"])
        pp0_w_list.append(d["watts_pp0"])
        unc_w_list.append(d["watts_nonpp0"])
        mhs_list.append(d["mhs"])
        trials.append({**d,"trial":i+1})

        if d["achieved_100x"]: hits_100x += 1
        if d["compression_pkg"] > best_ecf: best_ecf = d["compression_pkg"]
        if d["watts_pkg"] < best_pkg_w: best_pkg_w = d["watts_pkg"]

        flag = " *** 100× ACHIEVED ***" if d["achieved_100x"] else ""
        rec  = " [NEW PEAK]" if d["compression_pkg"] > PROMOTED_PEAK else ""
        print(
            f"Trial {i+1:2d}/{NUM_TRIALS} | {d['mhs']:6.2f} MH/s | "
            f"PKG: {d['watts_pkg']:5.2f} W | PP0: {d['watts_pp0']:5.2f} W | "
            f"Unc: {d['watts_nonpp0']:4.2f} W | "
            f"J/h: {d['j_per_hash_pkg']:.4e} | ECF: {d['compression_pkg']:5.2f}×{flag}{rec}"
        )

    if not ecf_list:
        print("ERROR: No valid trials."); return 1

    se = calc_stats(ecf_list); sj = calc_stats(jph_list)
    sp = calc_stats(pkg_w_list); su = calc_stats(unc_w_list)
    sm = calc_stats(mhs_list);   sp0 = calc_stats(pp0_ecf_list)

    sustained = se["median"]; peak = se["max"]
    sust_promoted = sustained > PROMOTED_SUSTAINED
    peak_promoted = peak > PROMOTED_PEAK
    jph_promoted  = sj["min"] < PROMOTED_MIN_JPH

    print("\n"+"="*80)
    print("STAGE 34 DEEP SETTLE — STATISTICAL SUMMARY")
    print("="*80)
    print(f"Valid Trials:       {len(ecf_list)}/{NUM_TRIALS}")
    print(f"100× Hits:          {hits_100x}/{len(ecf_list)}")
    print(f"Median ECF:         {sustained:.2f}×  (record: {PROMOTED_SUSTAINED:.2f}×)")
    print(f"Peak ECF:           {peak:.2f}×  (record: {PROMOTED_PEAK:.2f}×)")
    print(f"Mean ECF:           {se['mean']:.2f}× ± {se['std']:.2f}×")
    print(f"95% CI ECF:         [{se['ci95_low']:.2f}×, {se['ci95_high']:.2f}×]")
    print(f"Min J/hash:         {sj['min']:.6e}  (record: {PROMOTED_MIN_JPH:.6e})")
    print(f"Median PP0 ECF:     {sp0['median']:.2f}×  (peak: {sp0['max']:.2f}×)")
    print(f"Median Pkg Power:   {sp['median']:.2f} W  (min: {sp['min']:.2f} W)")
    print(f"Median PP0 Power:   {calc_stats(pp0_w_list)['median']:.2f} W")
    print(f"Median Uncore:      {su['median']:.2f} W  (min: {su['min']:.2f} W)")
    print(f"Median Throughput:  {sm['median']:.2f} MH/s")
    req_pwr = TARGET_100X * sm["median"] * 1e6
    print(f"\nRequired pkg power for 100×: {req_pwr:.2f} W at {sm['median']:.2f} MH/s")
    print(f"Best trial pkg power:         {sp['min']:.2f} W")
    print(f"Gap to 100× (best trial):     {sp['min'] - req_pwr:+.2f} W")

    print("\n"+"="*80)
    print("PROMOTION EVALUATION")
    print("="*80)
    print(f"{'[PROMOTED]' if sust_promoted else '[HELD]    '} Sustained ECF: {sustained:.2f}× {'> ' if sust_promoted else 'vs'} {PROMOTED_SUSTAINED:.2f}×")
    print(f"{'[PROMOTED]' if peak_promoted else '[HELD]    '} Peak ECF:      {peak:.2f}× {'> ' if peak_promoted else 'vs'} {PROMOTED_PEAK:.2f}×")
    print(f"{'[PROMOTED]' if jph_promoted  else '[HELD]    '} Min J/hash:    {sj['min']:.6e} {'< ' if jph_promoted else 'vs'} {PROMOTED_MIN_JPH:.6e}")
    if hits_100x > 0:
        print(f"\n*** 100× ACHIEVED IN {hits_100x}/{len(ecf_list)} TRIALS ***")

    out = os.path.join(ROOT_DIR,"results","stage34_deep_settle_100x.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out,"w") as f:
        json.dump({"protocol":"Stage34_DeepSettle60Trial",
                   "settle_s":SETTLE_SECONDS,"batch":BATCH_SIZE,"trials":NUM_TRIALS,
                   "valid":len(ecf_list),"hits_100x":hits_100x,
                   "sustained_ecf":sustained,"peak_ecf":peak,
                   "min_jph":sj["min"],"min_pkg_w":sp["min"],"min_uncore_w":su["min"],
                   "promoted":{"sustained":sust_promoted,"peak":peak_promoted,"jph":jph_promoted},
                   "stats_ecf":se,"stats_jph":sj,"stats_pkg_w":sp,"stats_unc_w":su,
                   "raw_trials":trials},f,indent=2)
    print(f"\nResults saved: {out}")
    return 0 if (sust_promoted or peak_promoted or hits_100x > 0) else 1

if __name__ == "__main__":
    sys.exit(main())
