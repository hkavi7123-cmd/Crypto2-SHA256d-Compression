"""Stage 30: Statistical RAPL Validator & Exactness Audit.

Executes:
1. 30 Independent Physical Trials using native RAPL MSR hardware counters:
   - Evaluates optimal Stage 30 configuration (4 Gracemont E-cores, variant_b, 25M hashes/trial)
   - Computes median, mean, min, max, stddev, 95% CI
   - Reports whole-package ECF, PP0 silicon ECF, and J/hash
2. 1,000,000 Candidate Exactness Audit against trusted SHA-256d reference oracle:
   - Verifies FP = 0, FN = 0, Mismatches = 0
   - Multi-process parallelized across CPU cores
"""

import os
import sys
import json
import math
import subprocess
import random
import struct
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Dict, Any, List

ROOT_DIR = os.path.abspath(".")
sys.path.insert(0, ROOT_DIR)

from research.stage12_fpga.oracle.fpga_oracle import sha256d_oracle
from research.stage28_nexus.core.sha256_exact import precompute_chunk0_midstate
from research.stage29_predicate_compression.survivor_scaling.exact_ladder_engine import ExactLadderEngine

HARNESS_EXE = os.path.join(ROOT_DIR, "research", "stage27_100x", "stage27_harness.exe")
RESULTS_DIR = os.path.join(ROOT_DIR, "results", "stage30_energy_100x")
os.makedirs(RESULTS_DIR, exist_ok=True)

FROZEN_BASELINE_JOULES = 1.405988e-5
TARGET_100X_JOULES = 1.405988e-7

GENESIS_HEX = (
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
    "ffff001d1dac2b7c"
)
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
GENESIS_H76 = GENESIS_RAW[:76]
GENESIS_NONCE = int.from_bytes(GENESIS_RAW[76:80], "little")


def _audit_batch_worker(args):
    """Worker process: Audits a chunk of nonces against trusted SHA-256d oracle."""
    nonces, target_int = args
    midstate = precompute_chunk0_midstate(GENESIS_H76[:64])
    tail12 = GENESIS_H76[64:76]
    mismatches = 0
    fp = 0
    fn = 0

    hdr = bytearray(80)
    hdr[:76] = GENESIS_H76

    for n in nonces:
        passed, _, _, _ = ExactLadderEngine.evaluate_candidate_ladder(
            midstate, tail12, n, target_int
        )
        struct.pack_into("<I", hdr, 76, n)
        ref_d = sha256d_oracle(bytes(hdr))
        ref_passed = (int.from_bytes(ref_d, "little") <= target_int)

        if passed != ref_passed:
            mismatches += 1
            if passed:
                fp += 1
            else:
                fn += 1

    return len(nonces), mismatches, fp, fn


class StatisticalRaplValidator:
    """Executes authoritative 30-trial validation and 1,000,000 candidate exactness audit."""

    @classmethod
    def run_exactness_audit(cls, total_candidates: int = 1000000) -> Dict[str, Any]:
        print(f"\n[Audit] Starting {total_candidates:,} Candidate Exactness Audit...")
        t0 = time.time()
        target_diff1 = ExactLadderEngine.TARGETS["Target_3_Realistic_Diff1"]
        target_boundary = ExactLadderEngine.TARGETS["Target_5_Boundary"]

        all_tasks = []

        # 1. Genesis block cohort (20,000)
        genesis_cohort = [((GENESIS_NONCE + offset) & 0xFFFFFFFF) for offset in range(-10000, 10000)]
        all_tasks.append((genesis_cohort, target_diff1))

        # 2. Sequential nonces (200,000) in 4 chunks of 50,000
        for chunk_idx in range(4):
            seq_chunk = list(range(chunk_idx * 50000, (chunk_idx + 1) * 50000))
            all_tasks.append((seq_chunk, target_diff1))

        # 3. High boundary nonces (60,000)
        boundary_centers = [0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFE, 0xFFFFFFFF]
        for bc in boundary_centers:
            b_cohort = [((bc + delta) & 0xFFFFFFFF) for delta in range(-5000, 5000)]
            all_tasks.append((b_cohort, target_boundary))

        # 4. Pseudorandom nonces (720,000) in chunks of 45,000 (16 chunks)
        already_assigned = 20000 + 200000 + 60000
        remaining = total_candidates - already_assigned
        if remaining > 0:
            rng = random.Random(42)
            chunk_sz = 45000
            num_chunks = math.ceil(remaining / chunk_sz)
            for i in range(num_chunks):
                count = min(chunk_sz, remaining - i * chunk_sz)
                rand_chunk = [rng.randint(0, 0xFFFFFFFF) for _ in range(count)]
                all_tasks.append((rand_chunk, target_diff1))

        total_evaluated = 0
        total_mismatches = 0
        total_fp = 0
        total_fn = 0

        max_workers = min(8, os.cpu_count() or 4)
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            for count, mm, fp, fn in executor.map(_audit_batch_worker, all_tasks):
                total_evaluated += count
                total_mismatches += mm
                total_fp += fp
                total_fn += fn

        elapsed_s = time.time() - t0
        audit_res = {
            "total_candidates_audited": total_evaluated,
            "false_positives": total_fp,
            "false_negatives": total_fn,
            "mismatches": total_mismatches,
            "elapsed_seconds": round(elapsed_s, 2),
            "audit_rate_cands_per_sec": round(total_evaluated / elapsed_s, 2),
            "exactness_verdict": "PASSED (PERFECT)" if total_mismatches == 0 else "FAILED",
            "oracle": "Canonical SHA-256d (NIST FIPS 180-4 / Bitcoin Core)"
        }
        audit_path = os.path.join(RESULTS_DIR, "exactness_1m_audit.json")
        with open(audit_path, "w") as f:
            json.dump(audit_res, f, indent=2)
        print(f"  Exactness Audit Completed: Mismatches = {total_mismatches}, FP = {total_fp}, FN = {total_fn} in {elapsed_s:.2f}s")
        return audit_res

    @classmethod
    def run_30_trials(
        cls,
        threads: int = 4,
        affinity: str = "0F00",
        count: int = 25000000,
        trial_count: int = 30
    ) -> Dict[str, Any]:
        print(f"\n[Validation] Executing Authoritative {trial_count}-Trial Physical Validation Gate...")
        trials = []
        tmp_json = os.path.join(RESULTS_DIR, "_tmp_trial.json")

        for i in range(1, trial_count + 1):
            cmd = [
                HARNESS_EXE,
                "--kernel", "variant_b",
                "--threads", str(threads),
                "--affinity", affinity,
                "--count", str(count),
                "--priority", "critical",
                "--json", tmp_json,
                "--quiet"
            ]
            subprocess.run(cmd, check=True)
            with open(tmp_json, "r") as f:
                res = json.load(f)
            trials.append(res)
            print(f"  Trial {i:2d} / {trial_count} ({count:,} hashes) -> {res['throughput_mhs']:.2f} MH/s, Pkg={res['package_power_watts']:.2f} W, ECF={res['ecf_pkg']:.2f}x")

        if os.path.exists(tmp_json):
            try:
                os.remove(tmp_json)
            except OSError:
                pass

        # Aggregate Statistics
        pkg_ecfs = [t["ecf_pkg"] for t in trials]
        pp0_ecfs = [t["ecf_pp0"] for t in trials]
        throughputs = [t["throughput_mhs"] for t in trials]
        pkg_powers = [t["package_power_watts"] for t in trials]
        pp0_powers = [t["pp0_power_watts"] for t in trials]
        uncore_powers = [t["uncore_power_watts"] for t in trials]
        j_per_hashes = [t["j_per_hash_pkg"] for t in trials]

        def stats(arr, scientific=False):
            s_arr = sorted(arr)
            n = len(s_arr)
            med = s_arr[n // 2] if n % 2 != 0 else (s_arr[n // 2 - 1] + s_arr[n // 2]) / 2.0
            mean = sum(arr) / n
            std = math.sqrt(sum((x - mean) ** 2 for x in arr) / n) if n > 1 else 0.0
            ci95 = 1.96 * (std / math.sqrt(n)) if n > 1 else 0.0
            if scientific:
                return {
                    "median": float(f"{med:.6e}"),
                    "mean": float(f"{mean:.6e}"),
                    "min": float(f"{min(arr):.6e}"),
                    "max": float(f"{max(arr):.6e}"),
                    "stddev": float(f"{std:.6e}"),
                    "ci95_margin": float(f"{ci95:.6e}")
                }
            return {
                "median": round(med, 4),
                "mean": round(mean, 4),
                "min": round(min(arr), 4),
                "max": round(max(arr), 4),
                "stddev": round(std, 4),
                "ci95_margin": round(ci95, 4)
            }

        validation_summary = {
            "trials_executed": trial_count,
            "hashes_per_trial": count,
            "total_hashes_measured": trial_count * count,
            "package_ecf": stats(pkg_ecfs),
            "pp0_silicon_ecf": stats(pp0_ecfs),
            "throughput_mhs": stats(throughputs),
            "package_power_watts": stats(pkg_powers),
            "pp0_power_watts": stats(pp0_powers),
            "uncore_power_watts": stats(uncore_powers),
            "j_per_hash_pkg": stats(j_per_hashes, scientific=True),
            "peak_ram_mb": trials[0]["peak_working_set_mb"],
            "cpu_brand": trials[0]["cpu_brand"],
            "logical_processors": trials[0]["logical_processors"],
            "physical_cores": trials[0]["physical_cores"],
            "p_cores": trials[0]["p_cores"],
            "e_cores": trials[0]["e_cores"],
            "target_100x_gate": "ACHIEVED" if stats(pkg_ecfs)["median"] >= 100.0 else "NOT ACHIEVED",
            "classification": (
                "CASE A: ACHIEVED (ECF >= 100x)" if stats(pkg_ecfs)["median"] >= 100.0
                else "CASE B: CLOSE (90x - 100x)" if stats(pkg_ecfs)["median"] >= 90.0
                else "CASE C: PARTIAL (68x - 90x)" if stats(pkg_ecfs)["median"] >= 68.0
                else "CASE D: REGRESSION (< 68x)"
            )
        }

        val_path = os.path.join(RESULTS_DIR, "validation_30_trials.json")
        with open(val_path, "w") as f:
            json.dump(validation_summary, f, indent=2)
        print(f"  30-Trial Physical Validation Gate Completed -> Saved {val_path}")
        return validation_summary
