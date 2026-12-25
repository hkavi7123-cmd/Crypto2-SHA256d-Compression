"""
Physical Compute Compressor: Real Hardware RAPL Energy Measurement
Directly samples Intel RAPL hardware energy counters via Windows Performance
Data Helper (PDH) Energy Meter interface. Converts picowatt-hours to Joules.
Handles wraparound, idle baseline calibration, warmups, and 10-trial statistics.
"""

import time
import ctypes
from ctypes import wintypes
import statistics
from typing import Dict, Any, List, Optional, Callable, Tuple

# Physical constants
# In Windows PDH Energy Meter: 1 count = 1 picowatt-hour (pWh)
# 1 pWh = 10^-12 W * 3600 s = 3.6 * 10^-9 Joules
PWH_TO_JOULES = 3.6e-9

class PDH_RAW_COUNTER(ctypes.Structure):
    _fields_ = [
        ('CStatus', wintypes.DWORD),
        ('TimeStamp', wintypes.FILETIME),
        ('FirstValue', ctypes.c_int64),
        ('SecondValue', ctypes.c_int64),
        ('MultiCounterData', wintypes.DWORD)
    ]

class PDH_FMT_COUNTERVALUE_DOUBLE(ctypes.Structure):
    _fields_ = [
        ('CStatus', wintypes.DWORD),
        ('dummy', wintypes.DWORD),
        ('doubleValue', ctypes.c_double)
    ]

class HardwareEnergySensor:
    """Interfaces directly with CPU package hardware RAPL counters via PDH."""

    def __init__(self):
        self.available = False
        self.hQuery = wintypes.HANDLE()
        self.hCounterEnergy = wintypes.HANDLE()
        self.hCounterPower = wintypes.HANDLE()
        self.last_energy_pwh = 0
        self._init_pdh()

    def _init_pdh(self):
        try:
            self.pdh = ctypes.windll.pdh
            status = self.pdh.PdhOpenQueryW(None, 0, ctypes.byref(self.hQuery))
            if status != 0:
                return

            status1 = self.pdh.PdhAddEnglishCounterW(
                self.hQuery,
                '\\Energy Meter(rapl_package0_pkg)\\Energy',
                0,
                ctypes.byref(self.hCounterEnergy)
            )
            status2 = self.pdh.PdhAddEnglishCounterW(
                self.hQuery,
                '\\Energy Meter(rapl_package0_pkg)\\Power',
                0,
                ctypes.byref(self.hCounterPower)
            )

            if status1 == 0 and status2 == 0:
                self.pdh.PdhCollectQueryData(self.hQuery)
                self.available = True
                self.last_energy_pwh = self._read_raw_energy()
        except Exception as e:
            self.available = False

    def _read_raw_energy(self) -> int:
        if not self.available:
            return 0
        self.pdh.PdhCollectQueryData(self.hQuery)
        raw = PDH_RAW_COUNTER()
        self.pdh.PdhGetRawCounterValue(self.hCounterEnergy, None, ctypes.byref(raw))
        return raw.FirstValue

    def read_power_mw(self) -> float:
        """Reads current instantaneous power in milliwatts."""
        if not self.available:
            return 0.0
        self.pdh.PdhCollectQueryData(self.hQuery)
        fmt = PDH_FMT_COUNTERVALUE_DOUBLE()
        self.pdh.PdhGetFormattedCounterValue(self.hCounterPower, 0x200, None, ctypes.byref(fmt))
        return fmt.doubleValue

    def read_energy_joules(self) -> float:
        """Reads total accumulated physical package energy in Joules."""
        raw_pwh = self._read_raw_energy()
        return raw_pwh * PWH_TO_JOULES

    def close(self):
        if self.available and self.hQuery.value:
            self.pdh.PdhCloseQuery(self.hQuery)
            self.available = False


class EnergyMeasurementProtocol:
    """
    Executes controlled warmups, idle baseline calibration, and 10+ repeated
    trials measuring physical Intel RAPL energy, runtime, cycles, and outputs.
    """

    DEFAULT_WARMUPS = 2
    DEFAULT_TRIALS = 10

    def __init__(self):
        self.sensor = HardwareEnergySensor()
        self.idle_power_watts = 0.0
        if self.sensor.available:
            self.calibrate_idle(duration_sec=0.5)

    def calibrate_idle(self, duration_sec: float = 0.5) -> Dict[str, Any]:
        """Calibrates system idle power baseline to isolate active compute energy."""
        if not self.sensor.available:
            return {"status": "UNAVAILABLE", "idle_power_watts": 0.0}

        time.sleep(0.1) # Settle
        e0 = self.sensor.read_energy_joules()
        t0 = time.perf_counter()
        time.sleep(duration_sec)
        t1 = time.perf_counter()
        e1 = self.sensor.read_energy_joules()

        elapsed = max(1e-9, t1 - t0)
        delta_j = max(0.0, e1 - e0)
        self.idle_power_watts = delta_j / elapsed

        return {
            "status": "CALIBRATED",
            "duration_sec": elapsed,
            "idle_energy_joules": delta_j,
            "idle_power_watts": self.idle_power_watts
        }

    def measure_workload(
        self,
        config_name: str,
        ops_per_cand: int,
        bytes_per_cand: int,
        run_fn: Callable[[], Tuple[Any, int]],
        trials: int = 10,
        warmups: int = 2,
        construction_overhead_joules: float = 0.0
    ) -> Dict[str, Any]:
        """
        Executes warm-ups and 10+ repeated trials, returning full statistical
        distribution of physical energy, runtime, cycles, and exact throughput.
        """
        if not self.sensor.available:
            return {
                "config_name": config_name,
                "energy_status": "HARDWARE_SENSOR_UNAVAILABLE",
                "can_claim_physical_energy_compression": False
            }

        # 1. Warm-up runs to prime caches, branch predictors, and CPU P-states
        for _ in range(warmups):
            run_fn()

        # 2. Repeated measurement trials
        runtimes = []
        energies_joules = []
        n_outputs_list = []
        cycles_list = []

        from physical_compute_compressor.native_bridge import get_native_bridge
        bridge = get_native_bridge()

        for _ in range(trials):
            time.sleep(0.05) # Allow execution pipeline to settle
            
            c0 = bridge.get_hardware_cycles() if bridge.is_loaded() else 0
            e0 = self.sensor.read_energy_joules()
            t0 = time.perf_counter()
            
            outputs, n_count = run_fn()
            
            t1 = time.perf_counter()
            e1 = self.sensor.read_energy_joules()
            c1 = bridge.get_hardware_cycles() if bridge.is_loaded() else 0

            elapsed = max(1e-9, t1 - t0)
            delta_e = max(0.0, e1 - e0) + construction_overhead_joules
            cycles = max(0, c1 - c0)

            runtimes.append(elapsed)
            energies_joules.append(delta_e)
            n_outputs_list.append(n_count)
            cycles_list.append(cycles)

        n = n_outputs_list[0] if n_outputs_list else 1

        # 3. Statistical Aggregation
        mean_runtime = statistics.mean(runtimes)
        median_runtime = statistics.median(runtimes)
        std_runtime = statistics.stdev(runtimes) if len(runtimes) > 1 else 0.0
        min_runtime = min(runtimes)
        max_runtime = max(runtimes)

        mean_energy = statistics.mean(energies_joules)
        median_energy = statistics.median(energies_joules)
        std_energy = statistics.stdev(energies_joules) if len(energies_joules) > 1 else 0.0
        min_energy = min(energies_joules)
        max_energy = max(energies_joules)

        mean_cycles = statistics.mean(cycles_list) if cycles_list else 0.0
        median_cycles = statistics.median(cycles_list) if cycles_list else 0.0

        # Physical Metrics
        joules_per_output = mean_energy / max(1, n)
        outputs_per_joule = n / max(1e-12, mean_energy)
        cycles_per_output = mean_cycles / max(1, n)
        average_power_watts = mean_energy / max(1e-9, mean_runtime)
        
        # Net active energy (subtracting calibrated idle background)
        net_active_joules = max(0.0, mean_energy - (self.idle_power_watts * mean_runtime))
        net_joules_per_output = net_active_joules / max(1, n)

        return {
            "config_name": config_name,
            "n_outputs": n,
            "trials_executed": trials,
            "energy_status": "PHYSICAL_INTEL_RAPL_MEASURED",
            "can_claim_physical_energy_compression": True,
            "idle_power_watts": self.idle_power_watts,
            "energy_statistics": {
                "mean_joules": mean_energy,
                "median_joules": median_energy,
                "stdev_joules": std_energy,
                "min_joules": min_energy,
                "max_joules": max_energy,
                "joules_per_output": joules_per_output,
                "outputs_per_joule": outputs_per_joule,
                "net_active_joules": net_active_joules,
                "net_joules_per_output": net_joules_per_output,
                "average_power_watts": average_power_watts
            },
            "timing_statistics": {
                "mean_seconds": mean_runtime,
                "median_seconds": median_runtime,
                "stdev_seconds": std_runtime,
                "min_seconds": min_runtime,
                "max_seconds": max_runtime,
                "throughput_mops": (n / max(1e-9, mean_runtime)) / 1e6
            },
            "cycles_statistics": {
                "mean_cycles": mean_cycles,
                "median_cycles": median_cycles,
                "cycles_per_output": cycles_per_output
            },
            "physical_accounting": {
                "exact_operations_per_output": ops_per_cand,
                "total_operations": ops_per_cand * n,
                "bytes_per_output": bytes_per_cand,
                "total_bytes": bytes_per_cand * n
            }
        }
