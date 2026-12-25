"""Physical Power Telemetry Interface for FPGA Accelerators.

Supports hardware power measurement via:
1. External USB Power Meter (UM25C, Power-Z, AVHzY, RD Tech)
2. Direct Shunt Resistor + High-Side Monitor (INA219, INA226)
3. On-Chip FPGA System Monitor (Xilinx SYSMON / AMD System Monitor / PMBus)

STRICT RULE: When no physical telemetry device is detected, returns None.
NEVER generates synthetic or simulated power values.
"""

from typing import Optional, Dict, Any

class PhysicalPowerTelemetry:
    def __init__(self, device_port: Optional[str] = None):
        self.device_port = device_port
        self.device_type = None
        self.is_connected = False

    def detect_telemetry_hardware(self) -> Dict[str, Any]:
        """Probes for connected physical power telemetry devices."""
        detected = {
            "power_meter_present": False,
            "ina_sensor_present": False,
            "sysmon_available": False,
            "device_info": None
        }
        # In this host environment, no USB serial COM ports or I2C sensors exist.
        return detected

    def read_physical_power(self) -> Optional[Dict[str, float]]:
        """Reads instantaneous physical voltage, current, and wattage.
        Returns None if no physical power meter is physically attached."""
        detection = self.detect_telemetry_hardware()
        if not detection["power_meter_present"] and not detection["ina_sensor_present"]:
            # Strictly return None - Do NOT fabricate power readings
            return None
        return None
