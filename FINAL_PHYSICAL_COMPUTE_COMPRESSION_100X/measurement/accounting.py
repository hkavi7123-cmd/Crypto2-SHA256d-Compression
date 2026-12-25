"""
FULL ENERGY ACCOUNTING & AUDIT
Calculates:
  E_total = E_construction + E_execution + E_verification
  E_per_output = E_total / N
  K_E = E_baseline / E_optimized
  Energy Reduction % = (1 - 1/K_E) * 100%
"""

from typing import Dict, Any

class EnergyAccounting:
    @staticmethod
    def compute_accounting(
        e_baseline_per_output: float,
        e_construction: float,
        e_execution: float,
        e_verification: float,
        batch_size: int
    ) -> Dict[str, Any]:
        e_total = e_construction + e_execution + e_verification
        e_per_output = e_total / batch_size
        k_e = e_baseline_per_output / e_per_output if e_per_output > 0 else 0.0
        reduction_pct = (1.0 - 1.0 / k_e) * 100.0 if k_e > 1.0 else 0.0

        return {
            "batch_size": batch_size,
            "e_baseline_per_output": e_baseline_per_output,
            "e_construction_joules": e_construction,
            "e_execution_joules": e_execution,
            "e_verification_joules": e_verification,
            "e_total_joules": e_total,
            "e_optimized_per_output": e_per_output,
            "compression_ratio_k_e": k_e,
            "energy_reduction_percent": reduction_pct
        }
