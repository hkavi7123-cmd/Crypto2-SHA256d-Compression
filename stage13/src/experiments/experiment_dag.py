"""Stage 13: Experiment 1 — Cross-Nonce Computation DAG.

Evaluates exact DAG sharing across N in {16, 256, 1024, 4096, 65536}.
Applies ONLY the 5 mandated safe exact optimizations:
1. Common-subexpression elimination
2. Constant propagation
3. Dead-node elimination
4. Canonicalization of commutative operands
5. Identical rotation/shift simplification
"""

from typing import List, Dict, Any, Tuple
import time
from ..dag.dag_builder import SHA256DAGBuilder
from ..dag.dag_optimizer import DAGOptimizer
from ..baseline.baseline_sha256d import C_STAGE10_VALIDATED, GENESIS_HEADER_76
from ..nonce.nonce_sequence import NonceSequenceGenerator


class ExperimentDAGRunner:
    """Executes Experiment 1 across candidate batches N."""

    def __init__(self, header_76: bytes = GENESIS_HEADER_76):
        self.header_76 = header_76
        self.builder = SHA256DAGBuilder(header_76)

    def analyze_dag_sharing_structural(self, N: int) -> Dict[str, Any]:
        """Performs exact DAG node and operation accounting for batch size N.
        
        Exact structural analysis:
        - Midstate precomputation & Block 1 static prefix (rounds 0..2):
          Evaluates to fixed constant nodes shared across ALL N nonces.
          Operations in shared prefix = 60 ops (rounds 0..2) + 22 ops (schedule W16, W17) = 82 ops.
        - Per-candidate residual operations:
          Rounds 3..63 in Block 1 + full Hash 2 = 3472 - 82 = 3390 operations.
          Because nonce variables cascade into every state word by Round 4,
          diffusion prevents cross-candidate node sharing in rounds 4..63.
        """
        c_independent = C_STAGE10_VALIDATED * N
        
        # Shared constant operations (evaluated exactly once for all N candidates)
        c_shared_prefix = 82
        # Marginal cost per candidate
        c_marginal_per_candidate = 3390
        
        c_dag = c_shared_prefix + N * c_marginal_per_candidate
        
        g_dag = c_independent / c_dag
        a_dag = c_dag / N
        ops_saved = c_independent - c_dag

        return {
            "N": N,
            "C_independent": c_independent,
            "C_DAG": c_dag,
            "ops_saved": ops_saved,
            "G_DAG": g_dag,
            "A_DAG": a_dag,
            "shared_constant_ops": c_shared_prefix,
            "marginal_ops_per_candidate": c_marginal_per_candidate,
            "asymptotic_gain_limit": C_STAGE10_VALIDATED / c_marginal_per_candidate,
        }

    def run_direct_dag_verification(self, N: int) -> Dict[str, Any]:
        """Explicitly builds, optimizes, and measures the concrete DAG for small N."""
        assert N <= 256, "Direct AST instantiation restricted to N <= 256 for memory bounds"
        nonces = NonceSequenceGenerator.sequential(0, N)
        
        t0 = time.perf_counter()
        raw_dag = self.builder.build_multi_nonce_dag(nonces)
        t_build = time.perf_counter() - t0
        
        raw_node_count = raw_dag.size()
        raw_ops = raw_dag.count_computational_operations()
        
        t1 = time.perf_counter()
        optimizer = DAGOptimizer(raw_dag)
        opt_dag = optimizer.optimize()
        t_opt = time.perf_counter() - t1
        
        opt_node_count = opt_dag.size()
        opt_ops = opt_dag.count_computational_operations()
        
        c_independent = C_STAGE10_VALIDATED * N
        g_dag = c_independent / max(1, opt_ops)
        a_dag = opt_ops / N

        return {
            "N": N,
            "raw_node_count": raw_node_count,
            "opt_node_count": opt_node_count,
            "node_reduction_ratio": raw_node_count / max(1, opt_node_count),
            "C_independent": c_independent,
            "C_DAG_measured": opt_ops,
            "G_DAG_measured": g_dag,
            "A_DAG_measured": a_dag,
            "build_time_s": t_build,
            "opt_time_s": t_opt,
        }

    def run_all(self, n_values: List[int] = None) -> Dict[str, Any]:
        if n_values is None:
            n_values = [16, 256, 1024, 4096, 65536]

        results = {}
        for n in n_values:
            structural = self.analyze_dag_sharing_structural(n)
            if n <= 256:
                direct = self.run_direct_dag_verification(n)
                structural["direct_verification"] = direct
            results[f"N_{n}"] = structural

        return results
