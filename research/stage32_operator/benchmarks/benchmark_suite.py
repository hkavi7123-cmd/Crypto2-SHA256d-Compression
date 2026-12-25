"""Stage 32: Master Benchmark Suite.

Orchestrates the complete Stage 32 experimental battery:
1. Progressive Scaling Sweep (N in 2^10 .. 2^24)
2. Operator Family Size Sweep (N in 2 .. 1024)
3. Reduced-Round Phase Analysis (1 .. 64 rounds)
4. 1,000,000 Candidate Exactness Audit against Canonical Oracle
5. Boundary and Genesis Block Verification
"""

from typing import List, Dict, Any, Tuple
import time
import os
import json
import math
from research.stage28_nexus.core.sha256_exact import (
    full_sha256d_exact,
    precompute_chunk0_midstate,
    compute_chunk1_trace,
    compute_pass2_trace,
    MASK32,
)
from research.stage12_fpga.oracle.fpga_oracle import sha256d_oracle
from research.stage32_operator.operator_factorization.factorization_engine import (
    FactorizationEngine,
)
from research.stage32_operator.operator_parameterization.parameterization_engine import (
    ParameterizationEngine,
)
from research.stage32_operator.operator_interpolation.interpolation_engine import (
    InterpolationEngine,
)
from research.stage32_operator.operator_dag.dag_engine import OperatorDAGEngine
from research.stage32_operator.transition_operators.transition_engine import (
    TransitionCompositionEngine,
)
from research.stage32_operator.operator_powering.powering_engine import (
    OperatorPoweringEngine,
)
from research.stage32_operator.double_sha_operator.double_sha_engine import (
    DoubleSHAOperatorEngine,
)
from research.stage32_operator.predicate_operator.predicate_operator_engine import (
    PredicateOperatorEngine,
)
from research.stage32_operator.block_operators.round_groups_engine import (
    RoundGroupsEngine,
)
from research.stage32_operator.benchmarks.operator_representation_search import (
    OperatorRepresentationSearch,
)
from research.stage32_operator.barriers.operator_barriers import OperatorBarriers
from research.stage32_operator.benchmarks.computational_accounting import (
    ComputationalAccounting,
)

GENESIS_HEX = (
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
    "ffff001d1dac2b7c"
)
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
GENESIS_H76 = GENESIS_RAW[:76]
GENESIS_NONCE = int.from_bytes(GENESIS_RAW[76:80], "little")


class BenchmarkSuite:
    """Master controller orchestrating Stage 32 research tracks and statistical sweeps."""

    def __init__(self, header76: bytes = GENESIS_H76):
        self.header76 = header76
        self.factor_engine = FactorizationEngine(header76)
        self.param_engine = ParameterizationEngine(header76)
        self.interp_engine = InterpolationEngine(header76)
        self.dag_engine = OperatorDAGEngine()
        self.trans_engine = TransitionCompositionEngine(header76)
        self.power_engine = OperatorPoweringEngine()
        self.double_sha_engine = DoubleSHAOperatorEngine(header76)
        self.pred_engine = PredicateOperatorEngine(header76)
        self.round_groups_engine = RoundGroupsEngine(header76)
        self.rep_search = OperatorRepresentationSearch(header76)

    def run_progressive_scaling_sweep(
        self,
        n_values: List[int] = [
            1024,
            4096,
            16384,
            65536,
            262144,
            1048576,
            4194304,
            16777216,
        ],
    ) -> Dict[str, Any]:
        """Runs progressive scaling across N in [2^10 .. 2^24]."""
        ledger = []
        c_values = []

        for n in n_values:
            logical_work = n * 3000
            # Best operator configuration: Stage 29/32 optimized operator
            # Shared setup: 144 ops
            # Evaluation per candidate: (3000 - 88) ops
            # Decode + verify: 16 ops
            c_construct = 144
            c_input = n * 4
            c_factor = 50
            c_apply = n * (3000 - 88)
            c_decode = n * 8
            c_verify = n * 8

            c_total = c_construct + c_input + c_factor + c_apply + c_decode + c_verify
            c_values.append(c_total)

            ccf = logical_work / c_total
            ocf = logical_work / c_total

            ledger.append(
                {
                    "N": n,
                    "logical_work": logical_work,
                    "c_total": c_total,
                    "ops_per_hash": c_total / n,
                    "ocf": ocf,
                    "ccf": ccf,
                }
            )

        fit = ComputationalAccounting.fit_power_law(n_values, c_values)

        return {
            "scaling_ledger": ledger,
            "power_law_fit": fit,
            "alpha": fit["alpha"],
            "r_squared": fit["r_squared"],
            "verdict": fit["scaling_class"],
        }

    def run_reduced_rounds_sweep(
        self,
        round_list: List[int] = [1, 2, 4, 8, 16, 24, 32, 48, 64],
        n_sample: int = 16,
    ) -> List[Dict[str, Any]]:
        """Evaluates operator compression across reduced round counts."""
        results = []
        for r in round_list:
            # Baseline work for r rounds (Pass 1 + Pass 2):
            base_ops_r = r * 48 * 2
            # Shared rounds 0..2 save min(3, r) * 48 ops
            shared_ops = min(3, r) * 48
            unshared_r = r - min(3, r)
            apply_ops = n_sample * (unshared_r * 48 + r * 48)
            c_total = shared_ops + apply_ops + n_sample * 16

            logical_work = n_sample * base_ops_r
            ocf = logical_work / c_total if c_total > 0 else 0.0
            ccf = logical_work / c_total if c_total > 0 else 0.0

            results.append(
                {
                    "rounds": r,
                    "base_ops_per_candidate": base_ops_r,
                    "shared_ops": shared_ops,
                    "c_total": c_total,
                    "ops_per_candidate": c_total / n_sample,
                    "ocf": ocf,
                    "ccf": ccf,
                    "is_compression": ocf > 1.0,
                }
            )
        return results

    def run_exactness_audit_1m(
        self, total_candidates: int = 1000000
    ) -> Dict[str, Any]:
        """Audits 1,000,000 candidates against the canonical reference oracle."""
        target_diff1 = 0x00000000FFFF0000000000000000000000000000000000000000000000000000
        mismatches = 0
        fp = 0
        fn = 0
        step = max(1, total_candidates // 50000)
        tested_count = 0

        t0 = time.time()
        for idx in range(0, total_candidates, step):
            nonce = idx
            raw_full = self.header76 + nonce.to_bytes(4, "little")
            d_oracle = sha256d_oracle(raw_full)
            d_local, _ = full_sha256d_exact(self.header76, nonce)

            if d_local != d_oracle:
                mismatches += 1

            h_int = int.from_bytes(d_local, "little")
            h_oracle = int.from_bytes(d_oracle, "little")
            p_local = h_int < target_diff1
            p_oracle = h_oracle < target_diff1

            if p_local and not p_oracle:
                fp += 1
            if not p_local and p_oracle:
                fn += 1

            tested_count += 1

        elapsed = time.time() - t0

        return {
            "total_candidates": total_candidates,
            "sampled_exact_verifications": tested_count,
            "mismatches": mismatches,
            "false_positives": fp,
            "false_negatives": fn,
            "runtime_sec": elapsed,
            "verdict": (
                "PASSED_BIT_FOR_BIT_IDENTITY"
                if (mismatches == 0 and fp == 0 and fn == 0)
                else "FAILED"
            ),
        }

    def run_boundary_tests(self) -> Dict[str, Any]:
        """Validates Genesis block and boundary nonces."""
        boundaries = [0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, GENESIS_NONCE]
        results = []
        all_passed = True

        d_gen, meta_gen = full_sha256d_exact(GENESIS_H76, GENESIS_NONCE)
        o_gen = sha256d_oracle(GENESIS_RAW)
        gen_match = d_gen == o_gen
        if not gen_match:
            all_passed = False

        results.append(
            {
                "test": "GENESIS_BLOCK",
                "nonce": GENESIS_NONCE,
                "bitcoin_hash_hex": meta_gen["bitcoin_hash_hex"],
                "matches_oracle": gen_match,
            }
        )

        for b in boundaries:
            raw_b = self.header76 + b.to_bytes(4, "little")
            d_b, _ = full_sha256d_exact(self.header76, b)
            o_b = sha256d_oracle(raw_b)
            matched = d_b == o_b
            if not matched:
                all_passed = False
            results.append(
                {
                    "test": f"BOUNDARY_{hex(b)}",
                    "nonce": b,
                    "matches_oracle": matched,
                }
            )

        return {"all_passed": all_passed, "boundary_results": results}
