"""
Physical Compute Compressor: Instrumentation & Hardware Accounting
Tracks CPU cycles, arithmetic/logical operations, loads, stores,
memory traffic (bytes loaded/stored), and register spills avoided.
"""

import time
from dataclasses import dataclass, field
from typing import Dict, Any, Optional

@dataclass
class PhysicalExecutionLedger:
    """Comprehensive hardware accounting ledger for exact workloads."""
    n_outputs: int = 0
    
    # Operation counts
    arithmetic_instructions: int = 0
    logical_instructions: int = 0
    branch_instructions: int = 0
    load_instructions: int = 0
    store_instructions: int = 0
    
    # Memory and Dataflow
    bytes_loaded: int = 0
    bytes_stored: int = 0
    register_intermediates_kept: int = 0
    intermediate_memory_spills_avoided: int = 0
    
    # Hardware Telemetry
    hardware_cycles: int = 0
    wall_clock_seconds: float = 0.0
    cpu_seconds: float = 0.0
    
    # Physical Energy
    energy_status: str = "PENDING"
    energy_joules_measured: Optional[float] = None
    idle_power_watts: float = 0.0
    net_active_joules: Optional[float] = None
    
    # Derived Rates
    total_operations: int = 0
    operations_per_output: float = 0.0
    bytes_per_output: float = 0.0
    cycles_per_output: float = 0.0
    joules_per_output: float = 0.0
    outputs_per_joule: float = 0.0
    throughput_outputs_per_sec: float = 0.0

    def finalize(self):
        """Computes derived metrics and rates."""
        n = max(1, self.n_outputs)
        self.total_operations = (
            self.arithmetic_instructions +
            self.logical_instructions +
            self.branch_instructions
        )
        self.operations_per_output = self.total_operations / n
        self.bytes_per_output = (self.bytes_loaded + self.bytes_stored) / n
        self.cycles_per_output = self.hardware_cycles / n
        
        if self.wall_clock_seconds > 0:
            self.throughput_outputs_per_sec = self.n_outputs / self.wall_clock_seconds
            
        if self.energy_joules_measured is not None and self.energy_joules_measured > 0:
            self.joules_per_output = self.energy_joules_measured / n
            self.outputs_per_joule = n / self.energy_joules_measured
            if self.idle_power_watts > 0 and self.wall_clock_seconds > 0:
                idle_j = self.idle_power_watts * self.wall_clock_seconds
                self.net_active_joules = max(0.0, self.energy_joules_measured - idle_j)
            else:
                self.net_active_joules = self.energy_joules_measured

    def to_dict(self) -> Dict[str, Any]:
        return {
            "n_outputs": self.n_outputs,
            "operations_per_output": self.operations_per_output,
            "total_operations": self.total_operations,
            "bytes_per_output": self.bytes_per_output,
            "total_bytes_transferred": self.bytes_loaded + self.bytes_stored,
            "cycles_per_output": self.cycles_per_output,
            "hardware_cycles": self.hardware_cycles,
            "wall_clock_seconds": self.wall_clock_seconds,
            "cpu_seconds": self.cpu_seconds,
            "throughput_mops": (self.n_outputs / max(1e-9, self.wall_clock_seconds)) / 1e6,
            "energy_status": self.energy_status,
            "joules_measured": self.energy_joules_measured,
            "net_active_joules": self.net_active_joules,
            "joules_per_output": self.joules_per_output,
            "outputs_per_joule": self.outputs_per_joule
        }
