"""
Stage 20: Exactness and Integrity Validation
Verifies bit-for-bit fidelity (FP=0, FN=0, mismatches=0) across all workloads
using random, boundary, overflow, and adversarial test vectors.
"""

from typing import Dict, Any, List, Tuple
from stage20_physical.baseline import BaselineExecutor
from stage20_physical.optimized import OptimizedExecutor
from stage20_physical.workload import MASK32

ADVERSARIAL_TEST_VECTORS = [
    0x00000000,
    0x00000001,
    0xFFFFFFFF,
    0x7FFFFFFF,
    0x80000000,
    0x55555555,
    0xAAAAAAAA,
    0x33333333,
    0xCCCCCCCC,
    0x0F0F0F0F,
    0xF0F0F0F0,
    0x00FF00FF,
    0xFF00FF00,
    0x0000FFFF,
    0xFFFF0000,
    0x12345678,
    0x87654321,
    0xDEADBEEF,
    0xCAFEBABE,
    0x00000042,
    0x7FFFFFEE,
    0x80000001
]

class ExactnessValidator:
    """Validates bit-for-bit exactness of optimized dataflow vs baseline."""

    def __init__(self):
        self.baseline = BaselineExecutor()
        self.optimized = OptimizedExecutor()

    def validate_all_workloads(self) -> Dict[str, Any]:
        results = {
            "all_passed": True,
            "workloads": {},
            "total_tests": 0,
            "mismatches": 0,
            "false_positives": 0,
            "false_negatives": 0
        }

        # 1. Workload A (Integer Arithmetic)
        y_base_a, _ = self.baseline.run_workload_a(ADVERSARIAL_TEST_VECTORS)
        y_opt_a, _ = self.optimized.run_workload_a(ADVERSARIAL_TEST_VECTORS)
        mismatch_a = sum(1 for b, o in zip(y_base_a, y_opt_a) if b != o)
        results["workloads"]["A_integer_arithmetic"] = {
            "passed": (mismatch_a == 0),
            "mismatches": mismatch_a,
            "vectors_tested": len(ADVERSARIAL_TEST_VECTORS)
        }
        results["total_tests"] += len(ADVERSARIAL_TEST_VECTORS)
        results["mismatches"] += mismatch_a

        # 2. Workload B (Boolean Logic)
        y_base_b, _ = self.baseline.run_workload_b(ADVERSARIAL_TEST_VECTORS)
        y_opt_b, _ = self.optimized.run_workload_b(ADVERSARIAL_TEST_VECTORS)
        mismatch_b = sum(1 for b, o in zip(y_base_b, y_opt_b) if b != o)
        results["workloads"]["B_boolean_logic"] = {
            "passed": (mismatch_b == 0),
            "mismatches": mismatch_b,
            "vectors_tested": len(ADVERSARIAL_TEST_VECTORS)
        }
        results["total_tests"] += len(ADVERSARIAL_TEST_VECTORS)
        results["mismatches"] += mismatch_b

        # 3. Workload C (Vector Arithmetic)
        vec_inputs_c = [
            (v, (v + 1) & MASK32, (v ^ 0x55555555) & MASK32, (v >> 2) & MASK32)
            for v in ADVERSARIAL_TEST_VECTORS
        ]
        y_base_c, _ = self.baseline.run_workload_c(vec_inputs_c)
        y_opt_c, _ = self.optimized.run_workload_c(vec_inputs_c)
        mismatch_c = sum(1 for b, o in zip(y_base_c, y_opt_c) if b != o)
        results["workloads"]["C_vector_arithmetic"] = {
            "passed": (mismatch_c == 0),
            "mismatches": mismatch_c,
            "vectors_tested": len(vec_inputs_c)
        }
        results["total_tests"] += len(vec_inputs_c)
        results["mismatches"] += mismatch_c

        # 4. Workload D (Matrix Hadamard)
        y_base_d, _ = self.baseline.run_workload_d(vec_inputs_c)
        y_opt_d, _ = self.optimized.run_workload_d(vec_inputs_c)
        mismatch_d = sum(1 for b, o in zip(y_base_d, y_opt_d) if b != o)
        results["workloads"]["D_matrix_hadamard"] = {
            "passed": (mismatch_d == 0),
            "mismatches": mismatch_d,
            "vectors_tested": len(vec_inputs_c)
        }
        results["total_tests"] += len(vec_inputs_c)
        results["mismatches"] += mismatch_d

        # 5. Workload E (Polynomial Evaluation)
        y_base_e, _ = self.baseline.run_workload_e(ADVERSARIAL_TEST_VECTORS)
        y_opt_e, _ = self.optimized.run_workload_e(ADVERSARIAL_TEST_VECTORS)
        mismatch_e = sum(1 for b, o in zip(y_base_e, y_opt_e) if b != o)
        results["workloads"]["E_polynomial_evaluation"] = {
            "passed": (mismatch_e == 0),
            "mismatches": mismatch_e,
            "vectors_tested": len(ADVERSARIAL_TEST_VECTORS)
        }
        results["total_tests"] += len(ADVERSARIAL_TEST_VECTORS)
        results["mismatches"] += mismatch_e

        # 6. Workload F (ARX Computation)
        y_base_f, _ = self.baseline.run_workload_f(ADVERSARIAL_TEST_VECTORS)
        y_opt_f, _ = self.optimized.run_workload_f(ADVERSARIAL_TEST_VECTORS)
        mismatch_f = sum(1 for b, o in zip(y_base_f, y_opt_f) if b != o)
        results["workloads"]["F_arx_computation"] = {
            "passed": (mismatch_f == 0),
            "mismatches": mismatch_f,
            "vectors_tested": len(ADVERSARIAL_TEST_VECTORS)
        }
        results["total_tests"] += len(ADVERSARIAL_TEST_VECTORS)
        results["mismatches"] += mismatch_f

        # 7. Workload G (Stateful LFSR)
        y_base_g, _ = self.baseline.run_workload_g(0xACE1, 100)
        y_opt_g, _ = self.optimized.run_workload_g(0xACE1, 100)
        mismatch_g = sum(1 for b, o in zip(y_base_g, y_opt_g) if b != o)
        results["workloads"]["G_stateful_lfsr"] = {
            "passed": (mismatch_g == 0),
            "mismatches": mismatch_g,
            "vectors_tested": 100
        }
        results["total_tests"] += 100
        results["mismatches"] += mismatch_g

        # 8. Workload H (Large Batch Transformations)
        y_base_h, _ = self.baseline.run_workload_h(ADVERSARIAL_TEST_VECTORS)
        y_opt_h, _ = self.optimized.run_workload_h(ADVERSARIAL_TEST_VECTORS)
        mismatch_h = sum(1 for b, o in zip(y_base_h, y_opt_h) if b != o)
        results["workloads"]["H_batch_transform"] = {
            "passed": (mismatch_h == 0),
            "mismatches": mismatch_h,
            "vectors_tested": len(ADVERSARIAL_TEST_VECTORS)
        }
        results["total_tests"] += len(ADVERSARIAL_TEST_VECTORS)
        results["mismatches"] += mismatch_h

        # 9. Workload I (Reduced SHA-256)
        y_base_i, _ = self.baseline.run_workload_i(ADVERSARIAL_TEST_VECTORS)
        y_opt_i, _ = self.optimized.run_workload_i(ADVERSARIAL_TEST_VECTORS)
        mismatch_i = sum(1 for b, o in zip(y_base_i, y_opt_i) if b != o)
        results["workloads"]["I_reduced_sha256"] = {
            "passed": (mismatch_i == 0),
            "mismatches": mismatch_i,
            "vectors_tested": len(ADVERSARIAL_TEST_VECTORS)
        }
        results["total_tests"] += len(ADVERSARIAL_TEST_VECTORS)
        results["mismatches"] += mismatch_i

        # 10. Workload J (Full SHA-256d PoW)
        y_base_j, _ = self.baseline.run_workload_j(ADVERSARIAL_TEST_VECTORS)
        y_opt_j, _ = self.optimized.run_workload_j(ADVERSARIAL_TEST_VECTORS)
        mismatch_j = 0
        for b, o in zip(y_base_j, y_opt_j):
            if b[0] != o[0] or b[1] != o[1]:
                mismatch_j += 1
                if b[1] != o[1]:
                    if o[1]:
                        results["false_positives"] += 1
                    else:
                        results["false_negatives"] += 1
        results["workloads"]["J_full_sha256d"] = {
            "passed": (mismatch_j == 0),
            "mismatches": mismatch_j,
            "vectors_tested": len(ADVERSARIAL_TEST_VECTORS)
        }
        results["total_tests"] += len(ADVERSARIAL_TEST_VECTORS)
        results["mismatches"] += mismatch_j

        results["all_passed"] = (results["mismatches"] == 0 and results["false_positives"] == 0 and results["false_negatives"] == 0)
        return results
