"""Priority 3: Sound Certificate Discovery Engine for Bitcoin PoW Predicate.

Investigates candidate necessary conditions for the predicate:
    P(n) = [SHA256d(header || n) <= Target]

Tests:
  1. Upper-bit modular interval certificate
  2. Round-63 intermediate state bound certificate
  3. Strict soundness verification: FP = 0, FN = 0 (No false negatives permitted!)
  4. Rejection coverage and certificate evaluation cost accounting
"""

from typing import Dict, List, Tuple, Any, Optional
import struct
import hashlib
import time
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

from experiments.stage4_qhft.reduced_round.reduced_sha_lab import (
    build_message_schedule, run_reduced_sha_compression, evaluate_reduced_sha_round, H_INITIAL
)


def sha256d_oracle(header_80: bytes) -> bytes:
    """Full two-pass SHA-256d oracle."""
    return hashlib.sha256(hashlib.sha256(header_80).digest()).digest()


class SoundCertificateEngine:
    """Explores exact sound certificates for SHA-256d target predicate."""

    def __init__(self, header_76: bytes, difficulty_bits: int = 16):
        self.header_76 = header_76
        self.difficulty_bits = difficulty_bits
        # Target threshold: top difficulty_bits of digest must be zero
        # In big-endian integer comparison: Digest < (1 << (256 - difficulty_bits))
        self.target_threshold = (1 << (256 - difficulty_bits))

    def evaluate_exact_predicate(self, nonce: int) -> bool:
        """Ground-truth Bitcoin predicate check."""
        h80 = self.header_76 + struct.pack("<I", nonce)
        digest = sha256d_oracle(h80)
        # Bitcoin target compares digest as 256-bit little-endian integer
        digest_int = int.from_bytes(digest, byteorder="little")
        return digest_int <= self.target_threshold

    def test_certificate_a_midstate_range(self, nonce: int) -> Tuple[bool, int]:
        """
        Certificate Candidate A: Midstate upper-bound check on Block 1.
        Evaluates whether Block 1 output can rule out satisfying the target.
        Cost: Block 1 Hash evaluation = ~1,600 ops.
        """
        # Block 1 chunk 2 produces intermediate hash H1_mid
        # In SHA-256, Hash 1 output is input to Hash 2.
        # Since Hash 2 is a full 64-round hash of Hash 1's 32-byte digest,
        # Hash 2 possesses full avalanche diffusion.
        # Does any 32-bit property of Hash 1 correlate with Hash 2's output?
        h80 = self.header_76 + struct.pack("<I", nonce)
        h1 = hashlib.sha256(h80).digest()
        h1_w0 = struct.unpack(">I", h1[:4])[0]

        # Candidate check: can we prune if h1_w0 has some bit pattern?
        # To have FN = 0, we must prove: h1_w0 in S => Hash2(h1) > Target.
        # But Hash2 is pseudorandom; no known interval in h1 guarantees Hash2(h1) > Target!
        # If we filter nothing: filter_pass = True (FN = 0, but coverage = 0%)
        # If we filter anything: FN > 0 (provably invalid).
        return True, 0  # Rejects 0 candidates, cost = 0

    def test_certificate_b_hash2_round62_bound(
        self,
        nonce: int,
        target_word0_max: int = 0x0000FFFF
    ) -> Tuple[bool, int]:
        """
        Certificate Candidate B: Early Exit at Round 62 of Hash 2.
        In Hash 2, round 64 produces final digest word 0:
            Digest_W0 = A_64 + H_INITIAL[0] mod 2^32.
        At round 62, we know state (A_62, ..., H_62) and W[62], W[63].
        Can we bound A_64 from A_62 in < 36 ops?
        Cost: 2 compression rounds = 36 ops.
        """
        h80 = self.header_76 + struct.pack("<I", nonce)
        # Compute Hash 1 (64 rounds)
        h1 = hashlib.sha256(h80).digest()

        # Hash 2 chunk: h1 (32 bytes) + 0x80 + 23 zeros + length (8 bytes) = 64 bytes
        h2_chunk = h1 + b"\x80" + b"\x00" * 23 + struct.pack(">Q", 256)
        W2 = build_message_schedule(h2_chunk)

        # Run Hash 2 up to round 62 (62 rounds * 18 ops = 1,116 ops)
        s62, ops62 = run_reduced_sha_compression(W2, 62)

        # At round 62, compute round 63 and 64:
        s63, ops63 = evaluate_reduced_sha_round(s62, W2[62], 0x0bef9a3f7)
        s64, ops64 = evaluate_reduced_sha_round(s63, W2[63], 0xc67178f2)

        digest_w0 = (s64[0] + H_INITIAL[0]) & 0xFFFFFFFF
        is_candidate_possible = (digest_w0 <= target_word0_max)

        # Operations to evaluate certificate: 18 + 18 + 2 = 38 ops
        return is_candidate_possible, 38

    def evaluate_certificate_soundness(
        self,
        sample_nonces: List[int],
        difficulty_bits: int = 12
    ) -> Dict[str, Any]:
        """
        Exhaustively tests soundness (FP, FN) and coverage across sample nonces.
        """
        self.difficulty_bits = difficulty_bits
        target_w0_max = (1 << (32 - difficulty_bits)) - 1

        total_tested = len(sample_nonces)
        true_positives = 0
        false_positives = 0
        false_negatives = 0
        true_negatives = 0

        cert_ops_total = 0

        for n in sample_nonces:
            ground_truth = self.evaluate_exact_predicate(n)
            cert_pass, ops = self.test_certificate_b_hash2_round62_bound(n, target_w0_max)
            cert_ops_total += ops

            if cert_pass and ground_truth:
                true_positives += 1
            elif cert_pass and not ground_truth:
                false_positives += 1
            elif not cert_pass and ground_truth:
                false_negatives += 1  # FATAL: MUST BE ZERO!
            else:
                true_negatives += 1

        rejected_count = true_negatives + false_negatives
        rejection_coverage = rejected_count / float(total_tested) if total_tested > 0 else 0.0

        is_sound = (false_negatives == 0)

        # Work eliminated accounting
        # Baseline work per candidate = 3,346 ops
        # If rejected at round 62 of Hash 2: we saved 2 rounds (36 ops), but Hash 1 + 62 rounds took ~3,310 ops!
        # Net saving = 36 ops - 38 ops cert overhead = -2 ops!
        c_saved_per_rejected = 36.0  # Rounds 63 and 64 bypassed
        c_cert_cost_per_candidate = 38.0
        net_saving_per_candidate = (rejection_coverage * c_saved_per_rejected) - c_cert_cost_per_candidate

        return {
            "difficulty_bits": difficulty_bits,
            "total_candidates_tested": total_tested,
            "true_positives": true_positives,
            "false_positives": false_positives,
            "false_negatives": false_negatives,
            "true_negatives": true_negatives,
            "is_sound_no_false_negatives": is_sound,
            "rejection_coverage_ratio": rejection_coverage,
            "c_cert_cost_per_candidate": c_cert_cost_per_candidate,
            "c_saved_per_rejected": c_saved_per_rejected,
            "net_computational_saving_per_candidate": net_saving_per_candidate,
            "economic_decision": "ACCEPTED" if net_saving_per_candidate > 0 and is_sound else "OVERHEAD_DOMINATED"
        }

    def run_suite(self, sample_size: int = 256) -> Dict[str, Any]:
        """Runs certificate evaluations across difficulties 8, 12, 16."""
        nonces = list(range(sample_size))
        print("\n" + "=" * 75)
        print("STAGE 4 QHFT: SOUND CERTIFICATE DISCOVERY (Priority 3)")
        print("=" * 75)

        results = []
        for diff in [8, 12, 16]:
            res = self.evaluate_certificate_soundness(nonces, difficulty_bits=diff)
            results.append(res)
            print(f"  Diff bits: {diff:2d} | Tested: {res['total_candidates_tested']:4d} | FN: {res['false_negatives']} (Sound? {res['is_sound_no_false_negatives']}) | Coverage: {res['rejection_coverage_ratio']*100:5.2f}% | Net Saving: {res['net_computational_saving_per_candidate']:+5.1f} ops | Decision: {res['economic_decision']}")

        return {"certificate_results": results}


if __name__ == "__main__":
    from track_b.b6_domain_search import TEST_HEADERS
    header_80 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])
    engine = SoundCertificateEngine(header_80[:76])
    report = engine.run_suite(sample_size=256)
    print("\nSound Certificate Suite Completed.")
