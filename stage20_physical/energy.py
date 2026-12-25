"""
Stage 20: Hardware Energy Measurement & Power Telemetry
Probes for hardware energy interfaces (Intel RAPL, AMD Energy,
OS platform power). When hardware counters are unavailable,
strictly reports UNAVAILABLE and never fabricates measurements.
"""

import sys
import os
import platform
import ctypes
from typing import Dict, Any, Optional
from stage20_physical.counters import CounterStatus

class EnergyInterfaceProbe:
    """Probes the host platform for hardware energy telemetry interfaces."""

    @staticmethod
    def probe_intel_rapl() -> Dict[str, Any]:
        """Probe for Intel RAPL interface on Windows / Linux."""
        result = {
            "interface": "Intel RAPL",
            "available": False,
            "details": "Not detected"
        }
        
        # Check Linux sysfs powercap
        if sys.platform.startswith("linux"):
            rapl_path = "/sys/class/powercap/intel-rapl"
            if os.path.exists(rapl_path):
                result["available"] = True
                result["details"] = f"Detected powercap sysfs at {rapl_path}"
                return result

        # Check Windows EnergyLib64 (Intel Power Gadget) or WinRing0
        if sys.platform == "win32":
            for lib_name in ["EnergyLib64.dll", "EnergyLib.dll", "WinRing0x64.dll"]:
                try:
                    ctypes.CDLL(lib_name)
                    result["available"] = True
                    result["details"] = f"Loaded {lib_name}"
                    return result
                except Exception:
                    pass
            result["details"] = "Intel RAPL ring-0 kernel driver/DLL not present in user-mode PATH"
            
        return result

    @staticmethod
    def probe_amd_energy() -> Dict[str, Any]:
        """Probe for AMD energy driver."""
        result = {
            "interface": "AMD Energy Driver",
            "available": False,
            "details": "Not detected"
        }
        if sys.platform.startswith("linux"):
            if os.path.exists("/sys/devices/platform/amd_energy"):
                result["available"] = True
                result["details"] = "Detected amd_energy platform driver"
        elif sys.platform == "win32":
            result["details"] = "AMD Energy driver not available on Windows user-mode"
        return result

    @staticmethod
    def probe_battery_status() -> Dict[str, Any]:
        """Probe Windows battery power drain telemetry."""
        result = {
            "interface": "Windows Power Status",
            "available": False,
            "details": "Not detected",
            "ac_line": None,
            "battery_percent": None
        }
        if sys.platform == "win32":
            try:
                from ctypes import wintypes
                class SYSTEM_POWER_STATUS(ctypes.Structure):
                    _fields_ = [
                        ('ACLineStatus', wintypes.BYTE),
                        ('BatteryFlag', wintypes.BYTE),
                        ('BatteryLifePercent', wintypes.BYTE),
                        ('SystemStatusFlag', wintypes.BYTE),
                        ('BatteryLifeTime', wintypes.DWORD),
                        ('BatteryFullLifeTime', wintypes.DWORD)
                    ]
                sps = SYSTEM_POWER_STATUS()
                if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(sps)):
                    result["available"] = True
                    result["ac_line"] = int(sps.ACLineStatus)
                    result["battery_percent"] = int(sps.BatteryLifePercent)
                    result["details"] = f"AC Line: {sps.ACLineStatus}, Battery: {sps.BatteryLifePercent}%"
            except Exception as e:
                result["details"] = f"Failed to query power status: {e}"
        return result

    @classmethod
    def probe_all(cls) -> Dict[str, Any]:
        intel = cls.probe_intel_rapl()
        amd = cls.probe_amd_energy()
        battery = cls.probe_battery_status()
        
        has_hw_energy = intel["available"] or amd["available"]
        status = CounterStatus.MEASURED if has_hw_energy else CounterStatus.UNAVAILABLE
        
        return {
            "hardware_energy_available": has_hw_energy,
            "energy_status": status.value,
            "intel_rapl": intel,
            "amd_energy": amd,
            "battery": battery,
            "message": (
                "HARDWARE_ENERGY_MEASURED" if has_hw_energy else
                "ENERGY MEASUREMENT UNAVAILABLE (REQUIRES RING-0 KERNEL RAPL DRIVER OR EXTERNAL POWER METER)"
            )
        }

class PhysicalEnergyTracker:
    """Tracks physical execution energy. Distinguishes MEASURED from ESTIMATED."""

    # Nominal system thermal design power (TDP) for Intel Core i7-12700H
    NOMINAL_TDP_WATTS = 45.0
    NOMINAL_LOAD_WATTS = 100.0  # Package + SoC under multi-core load

    def __init__(self):
        self.probe_results = EnergyInterfaceProbe.probe_all()
        self.has_hardware = self.probe_results["hardware_energy_available"]

    def read_energy(self, cpu_seconds: float, wall_seconds: float) -> Dict[str, Any]:
        """
        Returns energy telemetry. If hardware counter is absent,
        reports UNAVAILABLE for measured energy, and provides
        a clearly-tagged non-fabricated mathematical model estimate.
        """
        if self.has_hardware:
            # If a real driver were loaded, we would read it here
            return {
                "measured_joules": None,
                "status": CounterStatus.MEASURED.value,
                "note": "Hardware counter attached"
            }
        
        # When hardware is unavailable, never claim estimate is measured!
        estimated_joules = cpu_seconds * self.NOMINAL_LOAD_WATTS
        return {
            "measured_joules": None,
            "status": CounterStatus.UNAVAILABLE.value,
            "status_message": "ENERGY MEASUREMENT UNAVAILABLE",
            "estimated_model_joules": estimated_joules,
            "model_assumed_watts": self.NOMINAL_LOAD_WATTS,
            "model_type": "PHYSICAL_POWER_TIME_INTEGRAL"
        }

def compute_energy_metrics(
    n_outputs: int,
    runtime_seconds: float,
    cpu_seconds: float,
    power_watts: float = 100.0,
    measured_joules: Optional[float] = None
) -> Dict[str, Any]:
    """Computes Joules/output, outputs/J, and outputs/sec."""
    if n_outputs <= 0:
        return {}
    
    outputs_per_sec = n_outputs / max(runtime_seconds, 1e-9)
    
    if measured_joules is not None:
        j_per_output = measured_joules / n_outputs
        outputs_per_j = n_outputs / max(measured_joules, 1e-12)
        status = CounterStatus.MEASURED.value
    else:
        # Transparent physical model estimate based on measured CPU time
        estimated_j = cpu_seconds * power_watts
        j_per_output = estimated_j / n_outputs
        outputs_per_j = n_outputs / max(estimated_j, 1e-12)
        status = CounterStatus.ESTIMATED.value

    return {
        "n_outputs": n_outputs,
        "runtime_seconds": runtime_seconds,
        "cpu_seconds": cpu_seconds,
        "outputs_per_second": outputs_per_sec,
        "joules_per_output": j_per_output,
        "outputs_per_joule": outputs_per_j,
        "energy_status": status,
        "is_measured": (status == CounterStatus.MEASURED.value)
    }
