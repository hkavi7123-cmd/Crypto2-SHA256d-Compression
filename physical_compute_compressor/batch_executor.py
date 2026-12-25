"""
Physical Compute Compressor: Batched Physical Execution Engine
Executes scaling sweeps across batch sizes N = 2^10, 2^12, 2^14, 2^16, 2^18, 2^20.
Measures E(N), E(N)/N, marginal energy mu_E(N), and power-law scaling exponent alpha.
"""

import math
import time
from typing import List, Dict, Any, Tuple
from physical_compute_compressor.energy_measurement import EnergyMeasurementProtocol
from physical_compute_compressor.native_bridge import get_native_bridge

class BatchedPhysicalExecutor:
    """Executes batched scaling sweeps to measure marginal energy behavior."""

    DEFAULT_BATCH_SIZES = [
        2**10,  # 1,024
        2**12,  # 4,096
        2**14,  # 16,384
        2**16,  # 65,536
        2**18,  # 262,144
        2**20   # 1,048,576
    ]

    def __init__(self, header76: bytes):
        assert len(header76) == 76
        self.header76 = header76
        self.bridge = get_native_bridge()
        self.protocol = EnergyMeasurementProtocol()

    def run_scaling_sweep(
        self,
        impl_type: int = 4, # Combined SHA-NI
        impl_name: str = "Stage10+Compressor",
        batch_sizes: List[int] = None,
        trials_per_size: int = 5
    ) -> Dict[str, Any]:
        """Runs batch scaling sweep measuring physical energy across N."""
        if batch_sizes is None:
            batch_sizes = self.DEFAULT_BATCH_SIZES

        sweep_results = []
        for n in batch_sizes:
            # We measure physical energy for N computations
            def run_fn():
                self.bridge.execute_batch(impl_type, self.header76, 0, n, collect_digests=False)
                return None, n

            res = self.protocol.measure_workload(
                config_name=f"{impl_name}_N{n}",
                ops_per_cand=3088 if impl_type != 0 else 3472,
                bytes_per_cand=96,
                run_fn=run_fn,
                trials=trials_per_size,
                warmups=1
            )
            
            mean_j = res["energy_statistics"]["mean_joules"]
            j_per_output = res["energy_statistics"]["joules_per_output"]
            sweep_results.append({
                "N": n,
                "energy_joules": mean_j,
                "joules_per_output": j_per_output,
                "outputs_per_joule": res["energy_statistics"]["outputs_per_joule"],
                "runtime_sec": res["timing_statistics"]["mean_seconds"],
                "mops": res["timing_statistics"]["throughput_mops"]
            })

        # Calculate marginal energy mu_E(N) and power law fit
        marginal_energies = []
        for i in range(len(sweep_results) - 1):
            dN = sweep_results[i+1]["N"] - sweep_results[i]["N"]
            dE = sweep_results[i+1]["energy_joules"] - sweep_results[i]["energy_joules"]
            mu = dE / max(1, dN)
            marginal_energies.append({
                "N_from": sweep_results[i]["N"],
                "N_to": sweep_results[i+1]["N"],
                "delta_N": dN,
                "delta_E_joules": dE,
                "marginal_joules_per_cand": mu
            })

        # Fit E(N) = a * N^alpha via log-log linear regression
        log_n = [math.log(p["N"]) for p in sweep_results]
        log_e = [math.log(max(1e-12, p["energy_joules"])) for p in sweep_results]
        
        n_pts = len(log_n)
        mean_ln = sum(log_n) / n_pts
        mean_le = sum(log_e) / n_pts
        
        num = sum((log_n[i] - mean_ln) * (log_e[i] - mean_le) for i in range(n_pts))
        den = sum((log_n[i] - mean_ln) ** 2 for i in range(n_pts))
        alpha = num / max(1e-12, den)
        ln_a = mean_le - alpha * mean_ln
        a_coeff = math.exp(ln_a)

        return {
            "impl_name": impl_name,
            "scaling_points": sweep_results,
            "marginal_energy_steps": marginal_energies,
            "power_law_fit": {
                "alpha_energy": alpha,
                "a_coefficient": a_coeff,
                "equation": f"E(N) = {a_coeff:.4e} * N^{alpha:.4f}",
                "is_sublinear": alpha < 0.99
            }
        }
