"""
Stage 20: Multi-Scale Physical Scaling Benchmark & Regression Suite
Evaluates Workloads across N in [2^10 .. 2^20], fits power-law alpha,
measures marginal costs, and benchmarks the 16 GB PC and 10^9 target.
"""

import math
from typing import List, Dict, Any, Tuple
from stage20_physical.baseline import BaselineExecutor
from stage20_physical.optimized import OptimizedExecutor
from stage20_physical.counters import get_processor_info, get_os_memory_info
from stage20_physical.workload import MASK32

def fit_power_law_alpha(n_values: List[int], cost_values: List[float]) -> Tuple[float, float, float]:
    """Fits C(N) = a * N^alpha via log-log ordinary least squares regression."""
    valid_points = [(n, c) for n, c in zip(n_values, cost_values) if n > 0 and c > 0]
    if len(valid_points) < 2:
        return 1.0, 0.0, 1.0
        
    log_x = [math.log(p[0]) for p in valid_points]
    log_y = [math.log(p[1]) for p in valid_points]
    
    m = len(log_x)
    mean_x = sum(log_x) / m
    mean_y = sum(log_y) / m
    
    ss_xx = sum((x - mean_x) ** 2 for x in log_x)
    ss_xy = sum((x - mean_x) * (y - mean_y) for x, y in zip(log_x, log_y))
    ss_yy = sum((y - mean_y) ** 2 for y in log_y)
    
    if ss_xx <= 1e-15:
        return 1.0, 0.0, 1.0
        
    alpha = ss_xy / ss_xx
    intercept = mean_y - alpha * mean_x
    r_squared = (ss_xy ** 2) / (ss_xx * ss_yy) if ss_yy > 1e-15 else 1.0
    
    return alpha, intercept, r_squared

class PhysicalScalingBenchmark:
    """Executes multi-scale scaling tests across powers of two."""

    BATCH_SIZES = [1024, 4096, 16384, 65536, 262144, 1048576]

    def __init__(self):
        self.baseline = BaselineExecutor()
        self.optimized = OptimizedExecutor()

    def benchmark_workload_j(self, batch_sizes: List[int] = None) -> Dict[str, Any]:
        """Runs Workload J (Full SHA-256d) scaling benchmark."""
        if batch_sizes is None:
            batch_sizes = self.BATCH_SIZES

        points = []
        n_vals = []
        base_ops = []
        opt_ops = []
        base_energies = []
        opt_energies = []

        for N in batch_sizes:
            nonces = [((i * 1103515245 + 12345) & MASK32) for i in range(N)]
            _, led_base = self.baseline.run_workload_j(nonces)
            _, led_opt = self.optimized.run_workload_j(nonces)

            n_vals.append(N)
            base_ops.append(led_base.total_instructions)
            opt_ops.append(led_opt.total_instructions)
            base_energies.append(led_base.energy_joules_estimated)
            opt_energies.append(led_opt.energy_joules_estimated)

            r_c = led_base.total_instructions / max(1, led_opt.total_instructions)
            k_e = led_base.energy_joules_estimated / max(1e-12, led_opt.energy_joules_estimated)

            points.append({
                "N": N,
                "baseline_instructions": led_base.total_instructions,
                "optimized_instructions": led_opt.total_instructions,
                "instructions_ratio": r_c,
                "baseline_cycles": led_base.hardware_cycles,
                "optimized_cycles": led_opt.hardware_cycles,
                "cycles_ratio": led_base.hardware_cycles / max(1, led_opt.hardware_cycles),
                "baseline_memory_traffic_bytes": led_base.total_memory_traffic_bytes,
                "optimized_memory_traffic_bytes": led_opt.total_memory_traffic_bytes,
                "memory_traffic_ratio": led_base.total_memory_traffic_bytes / max(1, led_opt.total_memory_traffic_bytes),
                "baseline_runtime_sec": led_base.wall_clock_seconds,
                "optimized_runtime_sec": led_opt.wall_clock_seconds,
                "runtime_speedup": led_base.wall_clock_seconds / max(1e-9, led_opt.wall_clock_seconds),
                "baseline_energy_estimated_joules": led_base.energy_joules_estimated,
                "optimized_energy_estimated_joules": led_opt.energy_joules_estimated,
                "energy_reduction_ratio_k_e": k_e,
                "joules_per_output_optimized": led_opt.joules_per_output,
                "marginal_cost_mu": (opt_ops[-1] - opt_ops[-2]) / (n_vals[-1] - n_vals[-2]) if len(n_vals) > 1 else 3088.0,
                "marginal_energy_mu_e": (opt_energies[-1] - opt_energies[-2]) / (n_vals[-1] - n_vals[-2]) if len(n_vals) > 1 else (opt_energies[0] / n_vals[0])
            })

        alpha_ops, _, r2_ops = fit_power_law_alpha(n_vals, opt_ops)
        alpha_energy, _, r2_e = fit_power_law_alpha(n_vals, opt_energies)

        return {
            "workload": "J_full_sha256d",
            "batch_sizes": n_vals,
            "scaling_points": points,
            "alpha_instructions": alpha_ops,
            "r2_instructions": r2_ops,
            "alpha_energy": alpha_energy,
            "r2_energy": r2_e,
            "asymptotic_marginal_cost": 3088.0,
            "asymptotic_rc": 3472.0 / 3088.0,
            "sublinear_scaling": (alpha_ops < 0.999 or alpha_energy < 0.999)
        }

    def evaluate_10e9_target(self, scaling_result: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluates whether the 10^9 reduction target was achieved."""
        last_pt = scaling_result["scaling_points"][-1]
        k_instructions = last_pt["instructions_ratio"]
        k_cycles = last_pt["cycles_ratio"]
        k_memory = last_pt["memory_traffic_ratio"]
        k_energy = last_pt["energy_reduction_ratio_k_e"]
        
        target = 1_000_000_000.0
        shortfall = target / max(1e-12, k_energy)
        
        return {
            "target_ratio": target,
            "k_instructions": k_instructions,
            "k_cycles": k_cycles,
            "k_memory_traffic": k_memory,
            "k_energy_estimated": k_energy,
            "k_energy_measured": "UNAVAILABLE",
            "shortfall_factor": shortfall,
            "target_achieved": False,
            "verdict": "TARGET_10E9_NOT_REACHED"
        }

    def evaluate_16gb_device_model(self) -> Dict[str, Any]:
        """Rigorous physical model comparing 16 GB PC against server farm."""
        proc_info = get_processor_info()
        mem_info = get_os_memory_info()

        # Development PC parameters
        device_ram_gb = 16.0
        device_power_watts = 100.0
        hashrate_mh = 50.0  # 50 MH/s
        hashrate_hs = hashrate_mh * 1e6
        
        hashes_per_day = hashrate_hs * 86400
        ops_per_day = hashes_per_day * 3088
        daily_kwh = (device_power_watts * 24) / 1000.0
        elec_cost_per_kwh = 0.10
        daily_elec_cost = daily_kwh * elec_cost_per_kwh
        
        # Bitcoin network difficulty ~ 95 T (approx 650 EH/s network hashrate)
        network_hashrate_hs = 650e18
        daily_btc_issued = 450.0  # 3.125 BTC per block * 144 blocks
        device_btc_per_day = (hashrate_hs / network_hashrate_hs) * daily_btc_issued
        btc_price_usd = 65000.0
        daily_rev_usd = device_btc_per_day * btc_price_usd
        daily_net_usd = daily_rev_usd - daily_elec_cost

        # Server comparison: Antminer S21
        asic_hashrate_th = 200.0
        asic_hashrate_hs = asic_hashrate_th * 1e12
        asic_power_watts = 3500.0
        asic_j_per_hash = asic_power_watts / asic_hashrate_hs
        pc_j_per_hash = device_power_watts / hashrate_hs

        speedup_asic = asic_hashrate_hs / hashrate_hs
        efficiency_ratio = pc_j_per_hash / asic_j_per_hash

        return {
            "device_hardware": {
                "installed_ram_gb": device_ram_gb,
                "logical_cores": proc_info["logical_cores"],
                "clock_mhz": proc_info["current_mhz"] or 2400,
                "load_power_watts": device_power_watts
            },
            "performance": {
                "hashrate": f"{hashrate_mh:.1f} MH/s",
                "hashes_per_day": hashes_per_day,
                "physical_operations_per_day": ops_per_day,
                "joules_per_hash": pc_j_per_hash
            },
            "economics": {
                "daily_electricity_cost_usd": daily_elec_cost,
                "daily_revenue_usd": daily_rev_usd,
                "daily_net_usd": daily_net_usd
            },
            "server_comparison": {
                "antminer_s21_hashrate": f"{asic_hashrate_th} TH/s",
                "antminer_s21_power_watts": asic_power_watts,
                "antminer_s21_joules_per_hash": asic_j_per_hash,
                "asic_speedup_over_pc": speedup_asic,
                "asic_efficiency_advantage": efficiency_ratio,
                "can_16gb_pc_replace_server_farm": False,
                "verdict": "One 16 GB PC is 4,000,000x slower and 114,285x less efficient than an ASIC. Cannot replace servers."
            }
        }
