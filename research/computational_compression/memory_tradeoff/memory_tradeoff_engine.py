"""
Area 3: RAM Lookup / Time-Memory Tradeoff Engine
Investigates COMPUTE <-> MEMORY tradeoffs across KB, MB, GB, and theoretical RAM scales.
Measures preprocessing cost, memory construction, memory lookup access cost, and net work.
"""

from typing import Dict, Any, List
import math

class MemoryTradeoffEngine:
    def __init__(self):
        self.c_baseline = 3346

    def evaluate_memory_scales(self, batch_size: int = 1000000) -> Dict[str, Any]:
        """
        Evaluates precomputation tables across four distinct memory scales.
        """
        # Model 1: KB Scale — 16-bit Rotation & Sigma0 Table
        # Stores sigma0(x) for all 16-bit values.
        # Entries: 65,536 * 4 bytes = 256 KB.
        # Construction cost: 65,536 * 5 ALU ops = 327,680 ops.
        # Savings per candidate: Replaces 5 ALU ops with 2 memory lookups (for high/low 16 bits).
        # Memory lookup cost: 2 memory read ops (L1/L2 cache).
        # Net per-candidate savings: 5 ALU ops - 2 memory ops = 3 ops saved.
        # Remaining ops per candidate: 3,346 - 3 = 3,343 ops.
        c_construct_kb = 327680
        c_cand_kb = 3343
        w_total_kb = c_construct_kb + batch_size * c_cand_kb

        # Model 2: MB Scale — 24-bit Partial Schedule Table
        # Precomputes gamma0(x) for 24-bit inputs.
        # Entries: 16,777,216 * 4 bytes = 64 MB.
        # Construction cost: 16,777,216 * 6 ALU ops = 100,663,296 ops.
        # Savings per candidate: Replaces 6 ALU ops with 1 RAM lookup.
        # Net per-candidate savings: 6 ALU ops - 1 memory lookup = 5 ops saved.
        # Remaining ops per candidate: 3,346 - 5 = 3,341 ops.
        c_construct_mb = 100663296
        c_cand_mb = 3341
        w_total_mb = c_construct_mb + batch_size * c_cand_mb

        # Model 3: GB Scale — 32-bit Complete Message Schedule Table for Nonce Word
        # Precomputes entire 64-word message schedule for all 2^32 possible nonces for fixed block template!
        # Entries: 2^32 * 64 words * 4 bytes = 1,024 GB (1 TB).
        # If compressed to store only the 46 nonce-dependent words: 2^32 * 46 * 4 bytes = 736 GB.
        # Construction cost: 2^32 nonces * 448 expansion ops = ~1.92 * 10^12 operations.
        # Savings per candidate: Eliminates 448 message schedule expansion ops!
        # Lookup cost: 46 memory read ops per candidate.
        # Remaining ops per candidate: 3,346 - 448 + 46 = 2,944 ops.
        c_construct_gb = int(2**32 * 448)  # 1.92e12 ops
        c_cand_gb = 2944
        w_total_gb = c_construct_gb + batch_size * c_cand_gb

        # Model 4: Astronomical Scale — Complete Forward Rainbow Table for Hash 1
        # Maps 32-bit nonce to 256-bit Hash 1 output:
        # Table size: 2^32 * 32 bytes = 128 GB.
        # Construction cost: 2^32 nonces * 1,664 ops (Hash 1 Block 2) = ~7.15 * 10^12 operations.
        # Savings per candidate: Eliminates full Hash 1 Block 2 (1,664 ops).
        # Lookup cost: 8 memory read ops (256 bits).
        # Remaining ops per candidate: Full Hash 2 (1,682 ops).
        c_construct_rainbow = int(2**32 * 1664) # 7.15e12 ops
        c_cand_rainbow = 1682 + 8 # 1,690 ops
        w_total_rainbow = c_construct_rainbow + batch_size * c_cand_rainbow

        # What about precomputing Hash 2 to directly look up the final answer?
        # Hash 2 input is 256 bits: Table requires 2^256 * 32 bytes = ~3.7e78 GB (physically impossible).

        # Tradeoff table summary
        tradeoff_curve = [
            {
                "scale": "Baseline (No RAM Table)",
                "ram_bytes": 0,
                "construction_ops": 0,
                "ops_per_candidate": self.c_baseline,
                "total_work_for_1M": batch_size * self.c_baseline,
                "ccr_for_1M": 1.0000,
                "break_even_batch_size": 0
            },
            {
                "scale": "KB Scale (256 KB)",
                "ram_bytes": 256 * 1024,
                "construction_ops": c_construct_kb,
                "ops_per_candidate": c_cand_kb,
                "total_work_for_1M": w_total_kb,
                "ccr_for_1M": round((batch_size * self.c_baseline) / w_total_kb, 4),
                "break_even_batch_size": math.ceil(c_construct_kb / 3) # ~109,227 nonces
            },
            {
                "scale": "MB Scale (64 MB)",
                "ram_bytes": 64 * 1024 * 1024,
                "construction_ops": c_construct_mb,
                "ops_per_candidate": c_cand_mb,
                "total_work_for_1M": w_total_mb,
                "ccr_for_1M": round((batch_size * self.c_baseline) / w_total_mb, 4),
                "break_even_batch_size": math.ceil(c_construct_mb / 5) # ~20,132,660 nonces
            },
            {
                "scale": "TB Scale (736 GB, Full Schedule)",
                "ram_bytes": 736 * 1024 * 1024 * 1024,
                "construction_ops": c_construct_gb,
                "ops_per_candidate": c_cand_gb,
                "total_work_for_1M": w_total_gb,
                "ccr_for_1M": round((batch_size * self.c_baseline) / w_total_gb, 4),
                "break_even_batch_size": math.ceil(c_construct_gb / 402) # ~4.78 * 10^9 nonces
            },
            {
                "scale": "128 GB Rainbow Table (Hash 1 Complete)",
                "ram_bytes": 128 * 1024 * 1024 * 1024,
                "construction_ops": c_construct_rainbow,
                "ops_per_candidate": c_cand_rainbow,
                "total_work_for_1M": w_total_rainbow,
                "ccr_for_1M": round((batch_size * self.c_baseline) / w_total_rainbow, 4),
                "break_even_batch_size": math.ceil(c_construct_rainbow / 1656) # ~4.32 * 10^9 nonces
            }
        ]

        return {
            "area": "3. RAM Lookup / Time-Memory Tradeoff",
            "batch_size_tested": batch_size,
            "tradeoff_curve": tradeoff_curve,
            "scientific_takeaway": (
                "RAM tables shift work from online computation into precomputation. "
                "For batch sizes N < 2^32, table construction dominates total work (CCR < 1.0). "
                "Even with a 128 GB table precomputing full Hash 1 over all 2^32 nonces, "
                "Hash 2 must still be evaluated (1,690 ops), yielding a maximum asymptotic theoretical compression of 3,346 / 1,690 = 1.98x (far below 10^9)."
            )
        }
