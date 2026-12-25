"""Priority 2: Quantum-Inspired Classical State Basis & Spectral Analysis.

Investigates:
  1. Fast Walsh-Hadamard Transform (FWHT) on hash state bit-planes
  2. Singular Value Decomposition (SVD) and low-rank truncation
  3. Koopman dynamic mode decomposition (DMD) for state transition tracking
  4. Bitwise exactness of truncated spectral embeddings
"""

from typing import Dict, List, Tuple, Any
import numpy as np
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

from experiments.stage4_qhft.reduced_round.reduced_sha_lab import (
    ReducedRoundLaboratory, run_reduced_sha_compression
)


def fast_walsh_hadamard_transform(x: np.ndarray) -> np.ndarray:
    """
    Computes in-place fast Walsh-Hadamard Transform (FWHT) of vector of length 2^m.
    O(m 2^m) operations.
    """
    a = x.astype(float).copy()
    h = 1
    n = len(a)
    while h < n:
        for i in range(0, n, h * 2):
            for j in range(i, i + h):
                u = a[j]
                v = a[j + h]
                a[j] = u + v
                a[j + h] = u - v
        h *= 2
    return a


class QuantumSpectralBasisEngine:
    """Explores spectral, tensor, and low-rank state representations."""

    def __init__(self, header_76: bytes):
        self.lab = ReducedRoundLaboratory(header_76)

    def extract_state_matrix(self, nonces: List[int], rounds: int = 16) -> np.ndarray:
        """Extracts N x 256 binary state matrix across nonces."""
        binary_states = []
        for n in nonces:
            W = self.lab.generate_candidate_schedule(n)
            s_out, _ = run_reduced_sha_compression(W, rounds)
            bits = []
            for word in s_out:
                for b in range(32):
                    bits.append((word >> (31 - b)) & 1)
            binary_states.append(bits)
        return np.array(binary_states, dtype=float)

    def analyze_spectral_basis(self, nonces: List[int], rounds: int = 16) -> Dict[str, Any]:
        """
        Computes FWHT, SVD, and Koopman approximation on state trajectory.
        Evaluates whether truncated basis k < 256 can preserve exactness.
        """
        X = self.extract_state_matrix(nonces, rounds=rounds)
        N, D = X.shape  # D = 256

        # 1. Walsh-Hadamard Spectral Analysis on representative state vectors
        fwht_spectra = []
        spectral_entropies = []
        for row in X[:16]:
            spec = fast_walsh_hadamard_transform(row)
            # Energy distribution
            energy = (spec ** 2) / (np.sum(spec ** 2) + 1e-15)
            # Shannon spectral entropy
            ent = -np.sum(energy * np.log2(energy + 1e-15))
            fwht_spectra.append(spec)
            spectral_entropies.append(ent)

        mean_spectral_entropy = float(np.mean(spectral_entropies))
        max_possible_entropy = math.log2(256)  # 8.0 bits for completely flat spectrum

        # 2. Singular Value Decomposition & Low-Rank Truncation
        U, S, Vt = np.linalg.svd(X, full_matrices=False)
        total_energy = np.sum(S ** 2)
        variance_explained = np.cumsum(S ** 2) / total_energy

        # Test exactness of truncated reconstructions for k in [8, 16, 32, 64, 128, 200]
        truncation_results = {}
        for k in [8, 16, 32, 64, 128, 200]:
            if k > min(N, D):
                continue
            X_rec = np.dot(U[:, :k] * S[:k], Vt[:k, :])
            # Threshold back to {0, 1}
            X_rec_bin = (X_rec >= 0.5).astype(int)
            mismatches = int(np.sum(X_rec_bin != X.astype(int)))
            total_bits = N * D
            bit_error_rate = mismatches / float(total_bits)

            truncation_results[f"k_{k}"] = {
                "k": k,
                "dimension_ratio": k / 256.0,
                "variance_explained": float(variance_explained[k - 1]),
                "bitwise_mismatches": mismatches,
                "bit_error_rate": bit_error_rate,
                "is_bitwise_exact": (mismatches == 0)
            }

        # 3. Dynamic Mode Decomposition (Koopman Linear Operator)
        # S(t+1) approx K * S(t)
        # Train on first half, test on second half (out-of-sample generalization)
        split = N // 2
        X_train = X[:split, :]
        X_test = X[split:, :]

        X1_tr = X_train[:-1, :].T  # 256 x (split-1)
        X2_tr = X_train[1:, :].T   # 256 x (split-1)

        # Optimal least-squares K = X2 * pinv(X1)
        K_koopman = np.dot(X2_tr, np.linalg.pinv(X1_tr))

        # In-sample error
        X2_tr_pred = np.dot(K_koopman, X1_tr)
        in_sample_mismatches = int(np.sum((X2_tr_pred >= 0.5).astype(int) != X2_tr.astype(int)))
        in_sample_ber = in_sample_mismatches / float(X2_tr.size)

        # Out-of-sample generalization test
        X1_te = X_test[:-1, :].T
        X2_te = X_test[1:, :].T
        X2_te_pred = np.dot(K_koopman, X1_te)
        out_sample_mismatches = int(np.sum((X2_te_pred >= 0.5).astype(int) != X2_te.astype(int)))
        out_sample_ber = out_sample_mismatches / float(X2_te.size)

        return {
            "round_analyzed": rounds,
            "sample_size": N,
            "mean_spectral_entropy": mean_spectral_entropy,
            "spectral_entropy_ratio": mean_spectral_entropy / max_possible_entropy,
            "singular_values_top10": [float(x) for x in S[:10]],
            "truncation_exactness": truncation_results,
            "koopman_linear_prediction": {
                "matrix_shape": list(K_koopman.shape),
                "in_sample_ber": in_sample_ber,
                "out_of_sample_ber": out_sample_ber,
                "is_out_of_sample_exact": (out_sample_mismatches == 0)
            }
        }

    def run_suite(self) -> Dict[str, Any]:
        """Evaluates spectral properties across rounds 2, 4, 8, 16, 64."""
        nonces = list(range(256))
        print("\n" + "=" * 75)
        print("STAGE 4 QHFT: QUANTUM-INSPIRED SPECTRAL & SVD BASIS ANALYSIS (Priority 2)")
        print("=" * 75)

        results = []
        for r in [2, 4, 8, 16, 64]:
            analysis = self.analyze_spectral_basis(nonces, rounds=r)
            results.append(analysis)
            kp = analysis['koopman_linear_prediction']
            print(f"  Round r={r:2d} | Spectral Entropy: {analysis['mean_spectral_entropy']:.2f}/8.00 ({analysis['spectral_entropy_ratio']*100:.1f}%) | Koopman In-BER: {kp['in_sample_ber']*100:5.2f}% | Out-BER: {kp['out_of_sample_ber']*100:5.2f}% | Exact? {kp['is_out_of_sample_exact']}")

        return {"suite_results": results}


if __name__ == "__main__":
    from track_b.b6_domain_search import TEST_HEADERS
    header_80 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])
    engine = QuantumSpectralBasisEngine(header_80[:76])
    report = engine.run_suite()
    print("\nSpectral Basis Analysis Completed.")
