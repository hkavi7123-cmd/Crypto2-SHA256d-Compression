"""
Stage 21: Energy Scaling & Construction Accounting
Evaluates E(N) across batch sizes N in [2^10 .. 2^20], fits alpha_energy,
computes marginal energy mu_E(N), and tracks 4-part physical energy costs.
"""

import math
from typing import List, Dict, Any, Tuple
from stage20_physical.benchmark import fit_power_law_alpha

class EnergyScalingEngine:
    """Evaluates multi-batch energy scaling and lifetime amortization."""

    BATCH_SIZES = [1024, 4096, 16384, 65536, 262144, 1048576]

    @classmethod
    def evaluate_scaling(cls, batch_points: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Fits power-law alpha_energy and computes marginal energy mu_E(N).
        """
        n_vals = [pt["N"] for pt in batch_points]
        energy_vals = [pt["energy_total_joules"] for pt in batch_points]

        alpha_e, intercept, r2 = fit_power_law_alpha(n_vals, energy_vals)

        # Calculate marginal energies
        marginal_energies = []
        for i in range(len(batch_points)):
            if i == 0:
                mu_e = energy_vals[0] / n_vals[0]
            else:
                delta_e = energy_vals[i] - energy_vals[i - 1]
                delta_n = n_vals[i] - n_vals[i - 1]
                mu_e = delta_e / max(1, delta_n)
            marginal_energies.append(mu_e)
            batch_points[i]["marginal_energy_mu_e"] = mu_e

        is_sublinear = (alpha_e < 0.999)
        return {
            "batch_points": batch_points,
            "alpha_energy": alpha_e,
            "r_squared": r2,
            "is_sublinear": is_sublinear,
            "asymptotic_marginal_energy": marginal_energies[-1],
            "scaling_classification": (
                "POTENTIAL_SUBLINEAR_ENERGY_COMPRESSION" if is_sublinear else
                "CONSTANT_FACTOR_ENERGY_OPTIMIZATION"
            )
        }

    @staticmethod
    def calculate_lifecycle_accounting(n: int, e_execution: float) -> Dict[str, Any]:
        """
        Section 11: Construction-Cost Accounting.
        E_total = E_construction + E_execution + E_decode + E_verification.
        """
        # Construction: precomputing rounds 0..2 prefix words once per batch
        # 60 operations out of 3088N
        e_construction = e_execution * (60.0 / (3088.0 * n))
        e_verification = e_execution * (1.0 / 3088.0)  # predicate check
        e_decode = 0.0

        e_total = e_construction + e_execution + e_decode + e_verification
        e_per_output = e_total / max(1, n)

        return {
            "e_construction_joules": e_construction,
            "e_execution_joules": e_execution,
            "e_decode_joules": e_decode,
            "e_verification_joules": e_verification,
            "e_total_joules": e_total,
            "e_per_output_joules": e_per_output
        }
