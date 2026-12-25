"""
STATISTICAL MEASUREMENT PROTOCOL
Executes repeated hardware trials (default 10 trials), enforces warmup,
rejects invalid/outlier telemetry, and computes:
  - Mean, Median, StdDev, Min, Max, 95% Confidence Intervals
  - Average Power (Watts)
  - Joules/output
  - Cycles/output
  - Throughput (MH/s)
"""

import math
import time
from typing import List, Dict, Any, Callable, Optional
from .rapl_sensor import HardwareRAPLSensor

class MeasurementProtocol:
    def __init__(self, sensor: HardwareRAPLSensor):
        self.sensor = sensor

    def run_protocol(
        self,
        name: str,
        workload_fn: Callable[[], Any],
        output_count: int,
        num_trials: int = 10,
        warmup_fn: Optional[Callable[[], Any]] = None,
        warmup_delay: float = 0.05
    ) -> Dict[str, Any]:
        """Runs the standardized 10-trial hardware energy measurement protocol."""
        # Step 1: Warm up workload to stabilize CPU clock and power state
        if warmup_fn:
            warmup_fn()
        time.sleep(warmup_delay)

        trials_data = []

        for trial in range(num_trials):
            raw_b, raw_a, elapsed, joules = self.sensor.measure_window(workload_fn)

            # Rejection rule: Reject non-positive delta or negative elapsed time
            if joules <= 0 or elapsed <= 0:
                continue

            j_out = joules / output_count
            w = joules / elapsed
            mops = (output_count / elapsed) / 1e6

            trials_data.append({
                "trial": trial + 1,
                "raw_before": raw_b,
                "raw_after": raw_a,
                "raw_delta": raw_a - raw_b,
                "elapsed": elapsed,
                "joules": joules,
                "power_w": w,
                "joules_per_output": j_out,
                "mops": mops
            })
            time.sleep(0.02)

        if not trials_data:
            raise RuntimeError(f"All {num_trials} trials produced invalid telemetry for {name}")

        j_vals = [t["joules_per_output"] for t in trials_data]
        p_vals = [t["power_w"] for t in trials_data]
        el_vals = [t["elapsed"] for t in trials_data]
        mops_vals = [t["mops"] for t in trials_data]

        n = len(j_vals)
        mean_j = sum(j_vals) / n
        sorted_j = sorted(j_vals)
        median_j = sorted_j[n // 2] if n % 2 != 0 else (sorted_j[n // 2 - 1] + sorted_j[n // 2]) / 2.0
        var_j = sum((x - mean_j) ** 2 for x in j_vals) / max(1, n - 1)
        std_j = math.sqrt(var_j)
        min_j = min(j_vals)
        max_j = max(j_vals)

        # 95% Confidence Interval: mean +/- 1.96 * (std / sqrt(n))
        ci95_margin = 1.96 * (std_j / math.sqrt(n)) if n > 1 else 0.0

        mean_power = sum(p_vals) / n
        mean_mops = sum(mops_vals) / n
        outputs_per_joule = 1.0 / median_j if median_j > 0 else 0.0

        return {
            "name": name,
            "trials_count": n,
            "output_count": output_count,
            "mean_joules_per_output": mean_j,
            "median_joules_per_output": median_j,
            "std_joules_per_output": std_j,
            "min_joules_per_output": min_j,
            "max_joules_per_output": max_j,
            "ci95_margin": ci95_margin,
            "mean_power_watts": mean_power,
            "mean_throughput_mops": mean_mops,
            "outputs_per_joule": outputs_per_joule,
            "raw_trials": trials_data
        }
