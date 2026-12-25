"""
CANDIDATE MATRIX & PRE-VALIDATION EXPLORER
Evaluates all discovered operating points from the package floor attack:
  - Ranks candidates by Package J/hash
  - Executes 10 pre-validation exploratory trials on the top candidate
  - Quantifies whether median J/hash meets <= 1.405988e-7
Saves to experiments/package_floor_attack/candidate_matrix.json
"""

import subprocess
import re
import os
import json
import time

FROZEN_BASELINE = 1.405988e-5
TARGET_100X     = 1.405988e-7

def run_candidate_trial(count, threads, affinity="0F00", priority="critical"):
    cmd = [
        "miner.exe", "--energy-optimal",
        "--threads", str(threads),
        "--count", str(count),
        "--affinity", affinity,
        "--priority", priority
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
    non_pp0_jh = non_pp0_power / (mhs * 1e6) if mhs > 0 else 0.0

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
    print("BUILDING CANDIDATE MATRIX & RUNNING PRE-VALIDATION AUDIT")
    print("=" * 100)

    base_dir = os.path.dirname(os.path.abspath(__file__))

    # Top Candidate Configurations from our Package Floor Attack:
    candidate_configs = [
        {
            "id": "CANDIDATE_1_HIGH_TP_40M",
            "name": "Candidate 1: High-Throughput E-Cluster (40M Batch, Time-Critical)",
            "threads": 4,
            "count": 40000000,
            "affinity": "0F00",
            "priority": "critical"
        },
        {
            "id": "CANDIDATE_2_EXTENDED_128M",
            "name": "Candidate 2: Extended Batch Low-Variance (128M Batch, Time-Critical)",
            "threads": 4,
            "count": 128000000,
            "affinity": "0F00",
            "priority": "critical"
        },
        {
            "id": "CANDIDATE_3_LOW_VOLT_98TH",
            "name": "Candidate 3: Low-Voltage Scaled E-Cluster (98% Throttle, 30M Batch)",
            "threads": 4,
            "count": 30000000,
            "affinity": "0F00",
            "priority": "critical"
        }
    ]

    evaluated_candidates = []

    for cand in candidate_configs:
        print(f"\n---> Evaluating Candidate: {cand['name']} (5 exploratory trials)...")
        trials = []
        for tr in range(1, 6):
            res = run_candidate_trial(cand["count"], cand["threads"], cand["affinity"], cand["priority"])
            res["trial_idx"] = tr
            trials.append(res)
            print(f"  Trial #{tr}: {res['mhs']:6.2f} MH/s | PKG: {res['pkg_power_w']:5.2f} W, {res['pkg_j_per_hash']:12.6e} J/h ({res['pkg_compression']:5.2f}x) | PP0: {res['pp0_power_w']:5.2f} W ({res['pp0_compression']:6.2f}x) | Non-PP0: {res['non_pp0_power_w']:4.2f} W")
            time.sleep(0.05)

        n = len(trials)
        jh_vals = [t["pkg_j_per_hash"] for t in trials]
        sorted_jh = sorted(jh_vals)
        median_jh = sorted_jh[n//2]

        pp0_vals = [t["pp0_j_per_hash"] for t in trials]
        sorted_pp0 = sorted(pp0_vals)
        median_pp0 = sorted_pp0[n//2]

        cand_record = {
            "candidate_id": cand["id"],
            "name": cand["name"],
            "settings": cand,
            "summary": {
                "mean_mhs": sum(t["mhs"] for t in trials) / n,
                "mean_pkg_power_w": sum(t["pkg_power_w"] for t in trials) / n,
                "median_pkg_j_per_hash": median_jh,
                "min_pkg_j_per_hash": min(jh_vals),
                "median_pkg_compression": FROZEN_BASELINE / median_jh,
                "peak_pkg_compression": FROZEN_BASELINE / min(jh_vals),
                "median_pp0_j_per_hash": median_pp0,
                "median_pp0_compression": FROZEN_BASELINE / median_pp0,
                "mean_non_pp0_power_w": sum(t["non_pp0_power_w"] for t in trials) / n,
                "is_100x_package": (median_jh <= TARGET_100X),
                "is_100x_pp0": (median_pp0 <= TARGET_100X)
            },
            "trials": trials
        }
        evaluated_candidates.append(cand_record)

    # Rank candidates by median package J/hash
    evaluated_candidates.sort(key=lambda c: c["summary"]["median_pkg_j_per_hash"])
    best_candidate = evaluated_candidates[0]

    print("\n" + "=" * 100)
    print("CANDIDATE RANKING (LOWEST PACKAGE J/HASH)")
    print("=" * 100)
    for rank, c in enumerate(evaluated_candidates, 1):
        s = c["summary"]
        print(f"Rank {rank}: {c['name']:<70} | Median J/hash: {s['median_pkg_j_per_hash']:12.6e} ({s['median_pkg_compression']:5.2f}x) | PP0: {s['median_pp0_compression']:6.2f}x")

    print(f"\n[SECTION 20] PRE-VALIDATION: 10 EXPLORATORY TRIALS ON BEST CANDIDATE ({best_candidate['candidate_id']})...")
    preval_trials = []
    for tr in range(1, 11):
        res = run_candidate_trial(best_candidate["settings"]["count"], best_candidate["settings"]["threads"], best_candidate["settings"]["affinity"], best_candidate["settings"]["priority"])
        res["trial_idx"] = tr
        preval_trials.append(res)
        print(f"  Preval #{tr:02d}: {res['mhs']:6.2f} MH/s | PKG: {res['pkg_power_w']:5.2f} W, {res['pkg_j_per_hash']:12.6e} J/h ({res['pkg_compression']:5.2f}x) | PP0: {res['pp0_power_w']:5.2f} W ({res['pp0_compression']:6.2f}x)")
        time.sleep(0.05)

    n_pv = len(preval_trials)
    pv_jh = [t["pkg_j_per_hash"] for t in preval_trials]
    sorted_pv_jh = sorted(pv_jh)
    median_pv_jh = sorted_pv_jh[n_pv//2]

    best_candidate["pre_validation_10_trials"] = {
        "trials": preval_trials,
        "median_pkg_j_per_hash": median_pv_jh,
        "median_pkg_compression": FROZEN_BASELINE / median_pv_jh,
        "min_pkg_j_per_hash": min(pv_jh),
        "peak_pkg_compression": FROZEN_BASELINE / min(pv_jh),
        "meets_100x_gate": (median_pv_jh <= TARGET_100X)
    }

    out_payload = {
        "frozen_baseline": FROZEN_BASELINE,
        "target_100x": TARGET_100X,
        "ranked_candidates": evaluated_candidates,
        "best_candidate_id": best_candidate["candidate_id"],
        "pre_validation_result": best_candidate["pre_validation_10_trials"]
    }

    out_path = os.path.join(base_dir, "candidate_matrix.json")
    with open(out_path, "w") as f:
        json.dump(out_payload, f, indent=2)
    print(f"\n[DONE] Saved candidate matrix and pre-validation to: {out_path}")

if __name__ == "__main__":
    main()
