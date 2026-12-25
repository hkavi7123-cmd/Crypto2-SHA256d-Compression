"""Single reproducibility runner for Crypto2 final project validation."""

from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def log(msg: str) -> None:
    print(msg)


def check_artifact(path: str, name: str) -> bool:
    if os.path.isfile(path) and os.path.getsize(path) > 50:
        log(f"    - {name}: EXISTS ({os.path.getsize(path)} bytes)")
        return True
    else:
        log(f"    - {name}: MISSING or EMPTY")
        return False


def validate_artifacts() -> bool:
    log("\n[+] Step 1: Checking Required Final Artifacts...")
    artifacts = [
        (os.path.join(HERE, "research", "stage58", "final_cross_stage_results.json"), "final_cross_stage_results.json"),
        (os.path.join(HERE, "research", "stage58", "final_operation_comparison.json"), "final_operation_comparison.json"),
        (os.path.join(HERE, "research", "stage58", "final_validation_report.md"), "final_validation_report.md"),
        (os.path.join(HERE, "research", "stage58", "final_results_summary.md"), "final_results_summary.md"),
        (os.path.join(HERE, "FINAL_RESULTS.md"), "FINAL_RESULTS.md"),
        (os.path.join(HERE, "FINAL_METHODOLOGY.md"), "FINAL_METHODOLOGY.md"),
        (os.path.join(HERE, "FINAL_CONCLUSION.md"), "FINAL_CONCLUSION.md"),
        (os.path.join(HERE, "REPRODUCIBILITY.md"), "REPRODUCIBILITY.md"),
        (os.path.join(HERE, "README.md"), "README.md"),
    ]

    all_ok = True
    for path, name in artifacts:
        if not check_artifact(path, name):
            all_ok = False

    return all_ok


def validate_stage58_metrics() -> bool:
    log("\n[+] Step 2: Validating Stage 58 Synthesis Metrics...")
    results_path = os.path.join(HERE, "research", "stage58", "final_cross_stage_results.json")
    try:
        with open(results_path, "r", encoding="utf-8") as h:
            data = json.load(h)

        summary = data["project_summary"]
        stage_name = summary["strongest_validated_algorithmic_stage"]
        ccf = summary["strongest_stage_max_engine_ccf"]
        alpha = summary["strongest_stage_asymptotic_alpha"]
        net_ops = summary["strongest_stage_cumulative_net_ops_eliminated"]
        exact = summary["exactness_status"]
        recon = summary["reconstruction_mismatches"]
        state = summary["state_mismatches"]
        digest = summary["digest_mismatches"]
        pred = summary["predicate_mismatches"]
        fp = summary["FP"]
        fn = summary["FN"]

        log(f"    - Strongest Validated Stage: {stage_name}")
        log(f"    - Max Engine CCF: {ccf:.6f}")
        log(f"    - Asymptotic Alpha: {alpha:.6f}")
        log(f"    - Cumulative Net Ops Eliminated: {net_ops:,}")
        log(f"    - Exactness Status: {exact} (Mismatches: {recon}/{state}/{digest}/{pred}, FP={fp}, FN={fn})")

        valid = (
            "Stage 57" in stage_name
            and ccf > 1.033
            and alpha < 0.968
            and net_ops == 4941426
            and exact is True
            and recon == 0
            and state == 0
            and digest == 0
            and pred == 0
            and fp == 0
            and fn == 0
        )
        return valid

    except Exception as e:
        log(f"    - Error loading metrics: {e}")
        return False


def run_pytest_suite() -> bool:
    log("\n[+] Step 3: Executing Pytest Test Suite...")
    test_files = [
        "tests/test_stage57_part1.py",
        "tests/test_stage57_part2.py",
        "tests/test_stage58_final_synthesis.py",
        "tests/test_final_project.py",
    ]

    cmd = [sys.executable, "-m", "pytest"] + test_files
    log(f"    Running: {' '.join(cmd)}")

    res = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    if res.returncode == 0:
        log("    - All test suites PASSED successfully!")
        return True
    else:
        log("    - Pytest execution FAILED:")
        log(res.stdout)
        log(res.stderr)
        return False


def main() -> None:
    log("=" * 70)
    log("                  CRYPTO2 FINAL PROJECT VALIDATION")
    log("=" * 70)

    step1 = validate_artifacts()
    step2 = validate_stage58_metrics()
    step3 = run_pytest_suite()

    log("\n" + "=" * 70)
    if step1 and step2 and step3:
        log("FINAL VALIDATION RESULT: PASS")
        log("=" * 70)
        sys.exit(0)
    else:
        log("FINAL VALIDATION RESULT: FAIL")
        log("=" * 70)
        sys.exit(1)


if __name__ == "__main__":
    main()
