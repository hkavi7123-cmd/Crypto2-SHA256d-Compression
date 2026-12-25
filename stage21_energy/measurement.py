"""
Stage 21: Rigorous Measurement Protocol & Benchmarking Harness
Executes warm-up runs, repeated trials, statistical aggregation (mean, median,
std dev, min, max), idle power correction, and exact hardware cycle tracking.
"""

import time
import math
import statistics
from typing import List, Dict, Any, Callable, Tuple
from stage20_physical.counters import get_rdtsc, get_processor_info, ExecutionTimer
from stage20_physical.memory import MemoryTracker

class EnergyMeasurementProtocol:
    """Executes multi-run controlled measurement with statistical rigor."""

    WARMUP_RUNS = 2
    TRIAL_RUNS = 5

    def __init__(self):
        self.rdtsc = get_rdtsc()
        self.proc_info = get_processor_info()

    def measure_idle_baseline(self, duration_seconds: float = 0.5) -> Dict[str, Any]:
        """Measures system idle baseline to support idle-energy subtraction."""
        t0_wall = time.perf_counter_ns()
        t0_cpu = time.process_time_ns()
        t0_cycles = self.rdtsc.read()
        
        time.sleep(duration_seconds)
        
        t1_cycles = self.rdtsc.read()
        t1_cpu = time.process_time_ns()
        t1_wall = time.perf_counter_ns()
        
        wall_sec = (t1_wall - t0_wall) / 1e9
        cpu_sec = (t1_cpu - t0_cpu) / 1e9
        cycles = max(0, t1_cycles - t0_cycles)
        
        return {
            "idle_duration_seconds": wall_sec,
            "idle_cpu_seconds": cpu_sec,
            "idle_cycles": cycles,
            "idle_cpu_utilization": (cpu_sec / max(1e-9, wall_sec)) * 100.0,
            "assumed_idle_power_watts": 15.0  # System idle power baseline
        }

    def execute_with_protocol(
        self,
        config_name: str,
        ops_per_cand: int,
        bytes_per_cand: int,
        run_fn: Callable[[List[int]], Any],
        nonces: List[int]
    ) -> Dict[str, Any]:
        """Executes warm-ups, repeated measurement trials, and computes statistical distribution."""
        n = len(nonces)

        # 1. Warm-up runs (prime L1/L2 caches and interpreter tables)
        for _ in range(self.WARMUP_RUNS):
            run_fn(nonces[:min(n, 128)])

        # 2. Repeated measurement trials
        runtimes = []
        cpu_times = []
        cycles_list = []
        
        mem = MemoryTracker()
        mem.start()

        for _ in range(self.TRIAL_RUNS):
            timer = ExecutionTimer()
            timer.start()
            run_fn(nonces)
            timer.stop()
            
            runtimes.append(timer.wall_clock_seconds)
            cpu_times.append(timer.cpu_seconds)
            cycles_list.append(timer.elapsed_cycles)

        mem_info = mem.stop()

        # 3. Statistical Aggregations
        mean_runtime = statistics.mean(runtimes)
        median_runtime = statistics.median(runtimes)
        std_runtime = statistics.stdev(runtimes) if len(runtimes) > 1 else 0.0
        min_runtime = min(runtimes)
        max_runtime = max(runtimes)

        mean_cycles = statistics.mean(cycles_list)
        median_cycles = statistics.median(cycles_list)
        std_cycles = statistics.stdev(cycles_list) if len(cycles_list) > 1 else 0.0

        mean_cpu = statistics.mean(cpu_times)

        # Physical operations and memory
        total_ops = ops_per_cand * n
        total_bytes = bytes_per_cand * n
        
        # Energy status (No hardware counters available on Windows user-mode)
        energy_status = "ENERGY MEASUREMENT UNAVAILABLE"
        measured_joules = None
        
        # Thermal power model estimate (transparently identified as ESTIMATE)
        load_power_watts = 100.0
        estimated_joules = mean_cpu * load_power_watts
        
        return {
            "config_name": config_name,
            "n_outputs": n,
            "timing_statistics": {
                "mean_wall_seconds": mean_runtime,
                "median_wall_seconds": median_runtime,
                "stdev_wall_seconds": std_runtime,
                "min_wall_seconds": min_runtime,
                "max_wall_seconds": max_runtime,
                "mean_cpu_seconds": mean_cpu
            },
            "cycles_statistics": {
                "mean_cycles": mean_cycles,
                "median_cycles": median_cycles,
                "stdev_cycles": std_cycles,
                "cycles_per_output": mean_cycles / max(1, n)
            },
            "physical_accounting": {
                "operations_per_output": ops_per_cand,
                "total_operations": total_ops,
                "memory_bytes_per_output": bytes_per_cand,
                "total_memory_bytes": total_bytes,
                "peak_heap_mb": mem_info["peak_heap_mb"],
                "working_set_bytes": mem_info["os_working_set_bytes"]
            },
            "energy_telemetry": {
                "energy_status": energy_status,
                "measured_joules": measured_joules,
                "estimated_model_joules": estimated_joules,
                "model_assumed_watts": load_power_watts,
                "estimated_joules_per_output": estimated_joules / max(1, n),
                "estimated_outputs_per_joule": n / max(1e-12, estimated_joules)
            },
            "throughput": {
                "outputs_per_second": n / max(1e-9, mean_runtime)
            }
        }
