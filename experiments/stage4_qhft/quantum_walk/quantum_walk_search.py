"""Priority 5: Classical Quantum-Walk Search Field & Interference Analysis.

Implements a classical quantum-walk inspired state field over nonces:
    A_{t+1}(n) = sum_m K(n, m) A_t(m)

Tests:
  1. Discrete-time quantum walk (DTQW) unitary coin and shift operator on classical nonces
  2. Interference-derived candidate amplitude ranking score(n) = |A_T(n)|^2
  3. Correlation between quantum-walk probability peaks and true Bitcoin target satisfaction
  4. Work accounting: does the quantum-walk field reduce total physical computation?
"""

from typing import Dict, List, Tuple, Any
import struct
import hashlib
import numpy as np
import scipy.stats
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

from experiments.stage4_qhft.certificate.sound_certificate_engine import SoundCertificateEngine


class QuantumWalkSearchEngine:
    """Explores classical quantum-walk state evolution for candidate prioritization."""

    def __init__(self, num_nodes: int = 128):
        self.num_nodes = num_nodes
        # Discrete-time quantum walk with Hadamard coin
        # State vector: psi in C^(2 * num_nodes) (2 coin states: |0> left, |1> right)
        self.dim = 2 * num_nodes
        self.hadamard_coin = (1.0 / math.sqrt(2.0)) * np.array([
            [1.0, 1.0],
            [1.0, -1.0]
        ], dtype=complex)

    def initialize_walk(self, initial_position: int = 0) -> np.ndarray:
        """Initializes localized walker state at initial_position with symmetric coin."""
        psi = np.zeros(self.dim, dtype=complex)
        idx_0 = 2 * (initial_position % self.num_nodes)
        idx_1 = idx_0 + 1
        # Symmetric initial coin state (|0> + i |1>) / sqrt(2)
        psi[idx_0] = 1.0 / math.sqrt(2.0)
        psi[idx_1] = 1.0j / math.sqrt(2.0)
        return psi

    def step_walk(self, psi: np.ndarray) -> np.ndarray:
        """Applies coin operator C followed by shift operator S."""
        psi_coined = psi.copy()
        # 1. Apply Hadamard Coin at each node position
        for n in range(self.num_nodes):
            c_idx = 2 * n
            v = psi[c_idx:c_idx + 2]
            psi_coined[c_idx:c_idx + 2] = np.dot(self.hadamard_coin, v)

        # 2. Shift Operator: |0, n> -> |0, (n-1) mod N>, |1, n> -> |1, (n+1) mod N>
        psi_next = np.zeros_like(psi)
        for n in range(self.num_nodes):
            # Left shift for coin 0
            n_left = (n - 1) % self.num_nodes
            psi_next[2 * n_left] = psi_coined[2 * n]

            # Right shift for coin 1
            n_right = (n + 1) % self.num_nodes
            psi_next[2 * n_right + 1] = psi_coined[2 * n + 1]

        return psi_next

    def run_walk(self, steps: int = 30) -> np.ndarray:
        """Simulates walk for specified steps and returns probability distribution P(n)."""
        psi = self.initialize_walk(initial_position=self.num_nodes // 2)
        for _ in range(steps):
            psi = self.step_walk(psi)

        # Measure spatial probability density P(n) = |psi_0(n)|^2 + |psi_1(n)|^2
        prob_dist = np.zeros(self.num_nodes, dtype=float)
        for n in range(self.num_nodes):
            prob_dist[n] = (np.abs(psi[2 * n]) ** 2) + (np.abs(psi[2 * n + 1]) ** 2)

        return prob_dist

    def evaluate_search_correlation(
        self,
        cert_engine: SoundCertificateEngine,
        steps: int = 30
    ) -> Dict[str, Any]:
        """
        Evaluates whether quantum-walk interference peaks correlate with
        actual cryptographic digest values or hash target proximity.
        """
        prob_dist = self.run_walk(steps=steps)

        # Compute ground truth 32-bit digest values for each node as nonce
        digests_int = []
        for n in range(self.num_nodes):
            h80 = cert_engine.header_76 + struct.pack("<I", n)
            d = hashlib.sha256(hashlib.sha256(h80).digest()).digest()
            val = int.from_bytes(d[:4], byteorder="big")
            digests_int.append(val)

        # Rank correlation between quantum walk probability and cryptographic value
        spearman_corr, p_value = scipy.stats.spearmanr(prob_dist, digests_int)
        corr_val = float(spearman_corr) if not np.isnan(spearman_corr) else 0.0

        # Cost accounting:
        # Simulating the walk requires O(N * steps) complex ALU operations.
        # N=128, steps=30 => 128 * 30 * 8 = 30,720 operations!
        c_walk_operations = float(self.num_nodes * steps * 8)

        # Does it discard candidates? NO: prediction cannot discard candidates without proof.
        # Candidates eliminated = 0.
        return {
            "num_nodes": self.num_nodes,
            "walk_steps": steps,
            "spearman_rank_correlation": corr_val,
            "p_value": float(p_value) if not np.isnan(p_value) else 1.0,
            "c_quantum_walk_overhead_ops": c_walk_operations,
            "candidates_safely_eliminated": 0,
            "net_computational_saving": -c_walk_operations,
            "conclusion": (
                "Classical quantum-walk interference produces characteristic ballistically expanding "
                "probability distributions, but exhibits near-zero correlation with cryptographic SHA-256d "
                f"outputs (Spearman rho = {corr_val:+.4f}, p = {p_value:.3f}). "
                "Because prediction cannot discard candidates without exact proof, physical work is "
                f"increased by {c_walk_operations:,.0f} overhead operations with 0 candidates eliminated."
            )
        }


if __name__ == "__main__":
    from track_b.b6_domain_search import TEST_HEADERS
    header_80 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])
    cert_engine = SoundCertificateEngine(header_80[:76])
    qw = QuantumWalkSearchEngine(num_nodes=128)
    report = qw.evaluate_search_correlation(cert_engine, steps=30)
    print("\n" + "=" * 75)
    print("STAGE 4 QHFT: QUANTUM-WALK SEARCH FIELD (Priority 5)")
    print("=" * 75)
    print(f"  Nodes: {report['num_nodes']} | Steps: {report['walk_steps']} | Correlation: {report['spearman_rank_correlation']:+.4f} (p={report['p_value']:.4f})")
    print(f"  Overhead: {report['c_quantum_walk_overhead_ops']:,.0f} ops | Net Saving: {report['net_computational_saving']:+,.0f} ops")
    print(f"  Conclusion: {report['conclusion']}")
