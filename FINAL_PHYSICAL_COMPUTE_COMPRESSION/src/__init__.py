"""
Physical Compute Compressor
Attacks the physical execution cost of exact computation:
  - Compute Fusion
  - Register-Resident Dataflow
  - Shared Dataflow across Computations
  - Memory-Traffic Compression
  - Batched Physical Execution
  - Exact Transition Reuse
  - Hardware-Friendly Execution (AVX2 / SHA-NI)
  - Energy-Aware Scheduling (P-Core vs E-Core)
  - Real Intel RAPL Physical Energy Telemetry
"""

from physical_compute_compressor.engine import PhysicalComputeCompressorEngine
from physical_compute_compressor.instrumentation import PhysicalExecutionLedger
from physical_compute_compressor.energy_measurement import EnergyMeasurementProtocol, HardwareEnergySensor
from physical_compute_compressor.state_reuse import SharedStateGraph
from physical_compute_compressor.transition_cache import ExactTransitionCache
from physical_compute_compressor.buffer_manager import BufferManager
from physical_compute_compressor.memory_reuse import MemoryTrafficCompressor
from physical_compute_compressor.dataflow import DataflowPipeline
from physical_compute_compressor.scheduler import EnergyAwareScheduler
from physical_compute_compressor.batch_executor import BatchedPhysicalExecutor
from physical_compute_compressor.verification import ExactVerificationSuite
from physical_compute_compressor.benchmark import PhysicalCompressorBenchmark

__all__ = [
    "PhysicalComputeCompressorEngine",
    "PhysicalExecutionLedger",
    "EnergyMeasurementProtocol",
    "HardwareEnergySensor",
    "SharedStateGraph",
    "ExactTransitionCache",
    "BufferManager",
    "MemoryTrafficCompressor",
    "DataflowPipeline",
    "EnergyAwareScheduler",
    "BatchedPhysicalExecutor",
    "ExactVerificationSuite",
    "PhysicalCompressorBenchmark"
]
