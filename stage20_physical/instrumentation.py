"""
Stage 20: Physical Compute Cost Instrumentation & Cost Vector
Defines the transparent Physical Cost of Execution (PCE) vector
and comprehensive physical instrumentation ledger.
"""

from dataclasses import dataclass, asdict
from typing import Dict, Any, Tuple, Optional
from stage20_physical.counters import CounterStatus

@dataclass
class PCECostVector:
    """
    Physical Cost of Execution (PCE) Vector.
    Section 9: PCE = (instructions, cycles, memory_traffic, cache_misses, runtime, energy)
    Transparently reports every component separately; never collapses into an arbitrary number.
    """
    instructions: int
    cycles: int
    memory_traffic_bytes: int
    cache_misses: str  # UNAVAILABLE without hardware driver, or modeled count
    runtime_seconds: float
    energy_status: str
    energy_joules: Optional[float]
    energy_joules_estimated: float

    def to_tuple(self) -> Tuple[Any, ...]:
        return (
            self.instructions,
            self.cycles,
            self.memory_traffic_bytes,
            self.cache_misses,
            self.runtime_seconds,
            self.energy_joules if self.energy_status == CounterStatus.MEASURED.value else self.energy_status
        )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class PhysicalExecutionLedger:
    """Detailed breakdown of physical execution operations and resources."""
    n_outputs: int
    arithmetic_instructions: int = 0
    logical_instructions: int = 0
    load_instructions: int = 0
    store_instructions: int = 0
    branch_instructions: int = 0
    vector_instructions: int = 0
    register_intermediates_kept: int = 0
    total_instructions: int = 0
    
    # Memory movement
    bytes_loaded: int = 0
    bytes_stored: int = 0
    total_memory_traffic_bytes: int = 0
    
    # Timing and hardware cycles
    wall_clock_seconds: float = 0.0
    cpu_seconds: float = 0.0
    hardware_cycles: int = 0
    cycles_status: str = CounterStatus.MEASURED.value
    
    # Cache and branches
    cache_misses_status: str = "UNAVAILABLE (REQUIRES PRIVILEGED HARDWARE COUNTER)"
    branch_misses_status: str = "UNAVAILABLE (REQUIRES PRIVILEGED HARDWARE COUNTER)"
    
    # Energy
    energy_status: str = CounterStatus.UNAVAILABLE.value
    energy_joules_measured: Optional[float] = None
    energy_joules_estimated: float = 0.0
    
    # Derived rates
    instructions_per_output: float = 0.0
    cycles_per_output: float = 0.0
    memory_traffic_per_output_bytes: float = 0.0
    joules_per_output: float = 0.0
    outputs_per_second: float = 0.0

    def compute_totals_and_rates(self):
        self.total_instructions = (
            self.arithmetic_instructions
            + self.logical_instructions
            + self.load_instructions
            + self.store_instructions
            + self.branch_instructions
            + self.vector_instructions
        )
        self.total_memory_traffic_bytes = self.bytes_loaded + self.bytes_stored
        
        n = max(1, self.n_outputs)
        self.instructions_per_output = self.total_instructions / n
        self.cycles_per_output = self.hardware_cycles / n
        self.memory_traffic_per_output_bytes = self.total_memory_traffic_bytes / n
        
        if self.wall_clock_seconds > 0:
            self.outputs_per_second = self.n_outputs / self.wall_clock_seconds
        else:
            self.outputs_per_second = 0.0
            
        if self.energy_joules_measured is not None:
            self.joules_per_output = self.energy_joules_measured / n
        else:
            self.joules_per_output = self.energy_joules_estimated / n

    def to_pce_vector(self) -> PCECostVector:
        return PCECostVector(
            instructions=self.total_instructions,
            cycles=self.hardware_cycles,
            memory_traffic_bytes=self.total_memory_traffic_bytes,
            cache_misses=self.cache_misses_status,
            runtime_seconds=self.wall_clock_seconds,
            energy_status=self.energy_status,
            energy_joules=self.energy_joules_measured,
            energy_joules_estimated=self.energy_joules_estimated
        )

    def to_dict(self) -> Dict[str, Any]:
        self.compute_totals_and_rates()
        res = asdict(self)
        res["pce_vector"] = self.to_pce_vector().to_dict()
        return res
