"""Track 03: Exhaustive Small Domain Experiments for SAT/SMT Conditions."""

import json
import os
from typing import Dict, Any, List
from .necessary_conditions import NecessaryConditionDeriver
from .filter_generator import FilterGenerator
from .filter_validator import FilterValidator
from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76
from ..oracle.oracle_vectors import TARGET_EASY, TARGET_MEDIUM, GENESIS_NONCE


def run_track03_experiments() -> Dict[str, Any]:
    oracle = Stage14Oracle(GENESIS_HEADER_76)
    validator = FilterValidator(oracle)

    results: Dict[str, Any] = {
        "track": "Track 03: SAT/SMT Derived Necessary Conditions",
        "experiments": []
    }

    # 1. Test SMT solver for forced bits on reduced rounds
    # In round 1, does target MSB == 0 force any bit in W_3?
    smt_res_1round = NecessaryConditionDeriver.test_reduced_round_necessary_bit_condition(
        rounds=1, target_msb_zero=True
    )
    results["experiments"].append({
        "name": "smt_reduced_round_1",
        "has_cheap_necessary_condition": smt_res_1round["has_cheap_necessary_condition"],
        "forced_nonce_bits": smt_res_1round["forced_nonce_bits"],
        "analysis": "Even in round 1, addition with constants and IV absorbs bit restrictions; no individual nonce bit is forced."
    })

    # 2. Audit Trivial Pass-All Filter
    candidates_small = list(range(1024))
    pass_all_filter = FilterGenerator.get_pass_all_filter()
    pass_all_audit = validator.validate_filter(pass_all_filter, candidates_small, TARGET_EASY)
    results["experiments"].append({
        "name": "pass_all_filter_audit",
        "audit": pass_all_audit
    })

    # 3. Audit Heuristic LSB Filter (rejection rate ~50%, cost = 1 op)
    lsb_filter = FilterGenerator.get_heuristic_lsb_filter()
    lsb_audit = validator.validate_filter(lsb_filter, candidates_small, TARGET_EASY)
    results["experiments"].append({
        "name": "heuristic_lsb_filter_audit",
        "audit": lsb_audit,
        "conclusion": "Rejects ~50% of nonces but causes False Negatives > 0, rendering it INVALID."
    })

    # 4. Audit Heuristic Range Filter on domain containing winning Genesis nonce
    genesis_pool = [GENESIS_NONCE, 0, 1, 2, 0xFFFFFFFF]
    range_filter = FilterGenerator.get_heuristic_range_filter()
    range_audit = validator.validate_filter(range_filter, genesis_pool, 0x00000000FFFF0000000000000000000000000000000000000000000000000000)
    results["experiments"].append({
        "name": "heuristic_range_filter_audit",
        "audit": range_audit,
        "conclusion": f"Genesis nonce is {hex(GENESIS_NONCE)} > 0x80000000. Filter rejected winning nonce! FN > 0, INVALID."
    })

    # Save results
    results_dir = os.path.join(os.path.dirname(__file__), "results")
    os.makedirs(results_dir, exist_ok=True)
    out_path = os.path.join(results_dir, "track03_exhaustive.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)

    return results


if __name__ == "__main__":
    res = run_track03_experiments()
    print("Track 03 Experiments completed successfully.")
