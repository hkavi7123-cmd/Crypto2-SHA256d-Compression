"""
FINAL PHYSICAL COMPUTE COMPRESSION - ENGINE BRIDGE
Provides ctypes interface to the high-performance native engine (compressor_native.dll).
"""

import os
import sys
import ctypes
from typing import Optional

IMPL_ORIGINAL_BASELINE = 0
IMPL_STAGE10_SCALAR = 1
IMPL_STAGE20_PHYSICAL = 2
IMPL_PHYSICAL_COMPRESSOR_AVX2 = 3
IMPL_PHYSICAL_COMPRESSOR_SHANI = 4
IMPL_STAGE10_COMBINED_AVX2 = 5
IMPL_STAGE10_COMBINED_SHANI_4WAY = 6
IMPL_STAGE10_COMBINED_SHANI_MT8 = 7
IMPL_STAGE10_COMBINED_SHANI_MTP = 8
IMPL_STAGE10_COMBINED_SHANI_MTE = 9
IMPL_STAGE10_SHANI_2WAY = 10
IMPL_STAGE10_SHANI_2WAY_MTE = 11
IMPL_STAGE10_SHANI_2WAY_MT8 = 12
IMPL_STAGE10_SHANI_MASM_2WAY = 13
IMPL_STAGE10_SHANI_MASM_2WAY_MTE = 14
IMPL_STAGE10_SHANI_MASM_2WAY_MT8 = 15
IMPL_STAGE10_SHANI_INTERLEAVED_2WAY = 16
IMPL_STAGE10_SHANI_INTERLEAVED_2WAY_MTE = 17
IMPL_STAGE10_SHANI_4WAY_MASM = 18
IMPL_STAGE10_SHANI_4WAY_MASM_MTE = 19
IMPL_STAGE10_SHANI_OPT2WAY = 20
IMPL_STAGE10_SHANI_OPT2WAY_MTE = 21
IMPL_STAGE10_SHANI_CANDIDATE_A = 22
IMPL_STAGE10_SHANI_CANDIDATE_A_MTE = 23
IMPL_STAGE10_SHANI_CANDIDATE_B = 24
IMPL_STAGE10_SHANI_CANDIDATE_B_MTE = 25
IMPL_STAGE10_SHANI_CANDIDATE_C = 26
IMPL_STAGE10_SHANI_CANDIDATE_C_MTE = 27
IMPL_STAGE10_SHANI_CANDIDATE_D = 28
IMPL_STAGE10_SHANI_CANDIDATE_D_MTE = 29
IMPL_STAGE10_SHANI_ENERGY_OPT = 30
IMPL_STAGE10_SHANI_ENERGY_OPT_MTE = 31

class EngineBridge:
    def __init__(self):
        curr_dir = os.path.dirname(os.path.abspath(__file__))
        dll_path = os.path.join(curr_dir, "compressor_native.dll")
        if not os.path.exists(dll_path):
            # Fallback to physical_compute_compressor location
            alt_path = os.path.join(os.path.dirname(curr_dir), "physical_compute_compressor", "native", "compressor_native.dll")
            if os.path.exists(alt_path):
                dll_path = alt_path

        self.dll = ctypes.CDLL(dll_path)
        self.dll.get_hardware_cycles.restype = ctypes.c_uint64
        self.dll.set_cpu_affinity.argtypes = [ctypes.c_int]
        self.dll.execute_batch.argtypes = [
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_uint32,
            ctypes.c_uint32,
            ctypes.c_void_p
        ]
        self.dll.execute_batch_multithreaded.argtypes = [
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_uint32,
            ctypes.c_uint32,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_void_p
        ]

    def get_cycles(self) -> int:
        return self.dll.get_hardware_cycles()

    def set_affinity(self, core_id: int):
        self.dll.set_cpu_affinity(core_id)

    def execute_batch(
        self,
        impl_type: int,
        header76: bytes,
        start_nonce: int,
        count: int,
        collect_digests: bool = False
    ) -> Optional[bytes]:
        if collect_digests:
            buf = (ctypes.c_uint8 * (32 * count))()
            self.dll.execute_batch(impl_type, header76, start_nonce, count, ctypes.byref(buf))
            return bytes(buf)
        else:
            self.dll.execute_batch(impl_type, header76, start_nonce, count, None)
            return None

    def execute_batch_mt(
        self,
        impl_type: int,
        header76: bytes,
        start_nonce: int,
        count: int,
        num_threads: int = 4,
        core_mode: int = 1,
        collect_digests: bool = False
    ) -> Optional[bytes]:
        if collect_digests:
            buf = (ctypes.c_uint8 * (32 * count))()
            self.dll.execute_batch_multithreaded(impl_type, header76, start_nonce, count, num_threads, core_mode, ctypes.byref(buf))
            return bytes(buf)
        else:
            self.dll.execute_batch_multithreaded(impl_type, header76, start_nonce, count, num_threads, core_mode, None)
            return None

_global_bridge = None

def get_bridge() -> EngineBridge:
    global _global_bridge
    if _global_bridge is None:
        _global_bridge = EngineBridge()
    return _global_bridge
