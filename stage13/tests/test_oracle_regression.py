"""Tests for Oracle Regression and Zero False Positive / Negative Guarantees."""

import unittest
from stage13.src.verification.oracle import VerificationOracle
from stage13.src.nonce.nonce_sequence import NonceSequenceGenerator
from stage13.src.baseline.baseline_sha256d import (
    GENESIS_HEADER_76, sha256d_reference, pow_predicate_reference
)


class TestOracleRegression(unittest.TestCase):

    def test_oracle_boundary_nonces(self):
        boundaries = NonceSequenceGenerator.boundary_cases()
        targets = [
            1 << 255,               # Mid target
            1 << 252,               # High target
            (1 << 256) - 1,         # Boundary: all valid
            0,                      # Zero: none valid
        ]

        for nonce in boundaries:
            full_hdr = GENESIS_HEADER_76 + nonce.to_bytes(4, 'little')
            ref_digest = sha256d_reference(full_hdr)

            for target in targets:
                ref_pred = pow_predicate_reference(full_hdr, target)
                calc_pred = int.from_bytes(ref_digest, 'little') <= target

                is_fp, is_fn = VerificationOracle.verify_candidate(
                    GENESIS_HEADER_76, nonce, target, calc_pred, ref_digest
                )
                self.assertFalse(is_fp, f"False positive at nonce {nonce}, target {hex(target)}")
                self.assertFalse(is_fn, f"False negative at nonce {nonce}, target {hex(target)}")

    def test_oracle_random_sample(self):
        random_nonces = NonceSequenceGenerator.random_sample(200, seed=777)
        target = 1 << 255

        for nonce in random_nonces:
            full_hdr = GENESIS_HEADER_76 + nonce.to_bytes(4, 'little')
            ref_digest = sha256d_reference(full_hdr)
            ref_pred = pow_predicate_reference(full_hdr, target)
            calc_pred = int.from_bytes(ref_digest, 'little') <= target

            is_fp, is_fn = VerificationOracle.verify_candidate(
                GENESIS_HEADER_76, nonce, target, calc_pred, ref_digest
            )
            self.assertFalse(is_fp)
            self.assertFalse(is_fn)


if __name__ == '__main__':
    unittest.main()
