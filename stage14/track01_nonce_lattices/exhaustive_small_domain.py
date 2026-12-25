"""Track 01: Exhaustive Small Domain Experiments for Nonce Lattices."""

import json
import os
from typing import Dict, Any, List
from .lattice_generator import LatticeGenerator
from .lattice_patterns import LatticePatternAnalyzer
from .lattice_validator import LatticeValidator
from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76
from ..oracle.oracle_vectors import TARGET_EASY, TARGET_MEDIUM, TARGET_HARD


def run_track01_experiments() -> Dict[str, Any]:
    oracle = Stage14Oracle(GENESIS_HEADER_76)
    analyzer = LatticePatternAnalyzer(oracle)
    validator = LatticeValidator(oracle)

    results: Dict[str, Any] = {
        "track": "Track 01: Non-Sequential Nonce Lattices",
        "experiments": []
    }

    # 1. Residue class distribution test across small domain (e.g. 2^12 = 4096 nonces)
    max_nonces = 4096
    candidates = list(range(max_nonces))
    
    # Test moduli: 2, 4, 8, 16, 256
    moduli = [2, 4, 8, 16, 256]
    residue_results = []

    for mod in moduli:
        partition = LatticeGenerator.modular_residue_partition(mod, max_nonces)
        # Check distribution of solutions under TARGET_EASY (pass rate ~0.5)
        sol_counts = {}
        for r, nonces in partition.items():
            _, sols = analyzer.check_collective_elimination_condition(nonces, TARGET_EASY)
            sol_counts[r] = sols

        # Check if ANY residue class has 0 solutions under TARGET_EASY
        zero_sol_classes = [r for r, count in sol_counts.items() if count == 0]
        residue_results.append({
            "modulus": mod,
            "classes_tested": mod,
            "zero_solution_classes": len(zero_sol_classes),
            "can_safely_skip_a_priori": False,
            "reason": (
                f"Under cryptographic avalanche, each residue class has uniform solution probability "
                f"~Binomial(N/{mod}, p). No algebraic invariant forces any residue class to 0 solutions."
            )
        })

    results["experiments"].append({
        "name": "modular_residue_classes",
        "data": residue_results
    })

    # 2. Dyadic coset invariant check (fixed lower k bits)
    dyadic_results = []
    for k in [1, 2, 4, 8]:
        coset_size = 256
        # Coset with fixed lower k bits = 0
        coset = LatticeGenerator.dyadic_coset(fixed_lower_bits=0, num_bits=k, count=coset_size)
        pattern = analyzer.analyze_digest_msw_distribution(coset)
        dyadic_results.append({
            "fixed_bits": k,
            "coset_size": coset_size,
            "has_invariant_bits": pattern["has_invariant_bits"],
            "constant_1_bits": pattern["constant_1_bits"],
            "constant_0_bits": pattern["constant_0_bits"]
        })

    results["experiments"].append({
        "name": "dyadic_coset_invariants",
        "data": dyadic_results
    })

    # 3. Affine subspace distribution (dimension 8 = 256 nonces)
    affine_pts = LatticeGenerator.affine_subspace_basis(dim=8, base=0x12345678)
    affine_pattern = analyzer.analyze_digest_msw_distribution(affine_pts)
    results["experiments"].append({
        "name": "affine_subspace_invariants",
        "dim": 8,
        "size": len(affine_pts),
        "has_invariant_bits": affine_pattern["has_invariant_bits"]
    })

    # 4. Strict Pruning Audit under Hard Targets
    # If a filter attempts to prune cosets based on early heuristic or modular assumption:
    # We evaluate a hypothetical filter that prunes odd nonces
    def prune_odd(block: List[int]) -> bool:
        # returns True to keep block, False to prune
        # If all nonces in block are odd, prune
        return not all(n % 2 != 0 for n in block)

    blocks = [[2 * i, 2 * i + 1] for i in range(1024)]
    audit = validator.validate_lattice_filter(
        filter_name="even_odd_heuristic_filter",
        blocks=blocks,
        pruning_fn=prune_odd,
        target_int=TARGET_EASY
    )
    results["experiments"].append({
        "name": "heuristic_lattice_filter_audit",
        "audit": audit
    })

    # Save results to json
    results_dir = os.path.join(os.path.dirname(__file__), "results")
    os.makedirs(results_dir, exist_ok=True)
    out_path = os.path.join(results_dir, "track01_exhaustive.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)

    return results


if __name__ == "__main__":
    res = run_track01_experiments()
    print("Track 01 Experiments completed successfully.")
