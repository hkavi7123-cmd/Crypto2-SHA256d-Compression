"""Track 04: Exhaustive Small Domain Experiments for Target Filters."""

import json
import os
from typing import Dict, Any, List
from .filter_validator import TargetFilterValidator
from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76
from ..oracle.oracle_vectors import (
    GENESIS_TARGET_INT, TARGET_EASY, TARGET_MEDIUM, TARGET_HARD, GENESIS_NONCE
)


def run_track04_experiments() -> Dict[str, Any]:
    oracle = Stage14Oracle(GENESIS_HEADER_76)
    validator = TargetFilterValidator(oracle)

    results: Dict[str, Any] = {
        "track": "Track 04: Exact Target-Specific Filters",
        "experiments": []
    }

    # 1. Exhaustive small domain: 2^10 = 1024 sequential candidates under Genesis Target
    candidates_1k = list(range(1024))
    res_1k = validator.validate_cascaded_pipeline(candidates_1k, GENESIS_TARGET_INT)
    results["experiments"].append({
        "name": "genesis_target_1024_candidates",
        "data": res_1k
    })

    # 2. Adversarial Test Vector: Winning Genesis Nonce
    # Nonce 2083236893 MUST pass the filter!
    test_winning = [GENESIS_NONCE, 0, 1, 100, 0xFFFFFFFF]
    res_winning = validator.validate_cascaded_pipeline(test_winning, GENESIS_TARGET_INT)
    results["experiments"].append({
        "name": "winning_nonce_adversarial_test",
        "data": res_winning
    })

    # 3. Easy Target Test (50% threshold)
    res_easy = validator.validate_cascaded_pipeline(candidates_1k, TARGET_EASY)
    results["experiments"].append({
        "name": "easy_target_test",
        "data": res_easy
    })

    # Save results
    results_dir = os.path.join(os.path.dirname(__file__), "results")
    os.makedirs(results_dir, exist_ok=True)
    out_path = os.path.join(results_dir, "track04_exhaustive.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)

    return results


if __name__ == "__main__":
    res = run_track04_experiments()
    print("Track 04 Experiments completed successfully.")
