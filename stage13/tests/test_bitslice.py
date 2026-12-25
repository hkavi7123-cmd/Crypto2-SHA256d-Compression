"""Tests for Bitsliced SHA-256d Engine."""

import unittest
from stage13.src.bitslice.bitsliced_sha256 import BitslicedSHA256d
from stage13.src.baseline.baseline_sha256d import (
    GENESIS_HEADER_76, sha256d_reference
)


class TestBitslice(unittest.TestCase):

    def test_transpose_and_untranspose(self):
        engine = BitslicedSHA256d(width=4, header_76=GENESIS_HEADER_76)
        test_words = [0x12345678, 0x9ABCDEF0, 0x0F0F0F0F, 0xAAAAAAAA]
        bword = engine.transpose_nonces(test_words)

        # Reconstruct words from bit-planes
        reconstructed = []
        for lane in range(4):
            val = 0
            for bit in range(32):
                if (bword[bit] >> lane) & 1:
                    val |= (1 << bit)
            reconstructed.append(val)
        self.assertEqual(reconstructed, test_words)

    def test_bitslice_execution_exactness(self):
        width = 8
        engine = BitslicedSHA256d(width=width, header_76=GENESIS_HEADER_76)
        nonces = [0, 1, 2, 3, 100, 255, 65535, 1000000]

        digests, metrics = engine.process_batch(nonces)
        self.assertEqual(len(digests), width)

        for i, nonce in enumerate(nonces):
            full_hdr = GENESIS_HEADER_76 + nonce.to_bytes(4, 'little')
            ref = sha256d_reference(full_hdr)
            self.assertEqual(digests[i], ref, f"Bitslice lane {i} mismatch at nonce {nonce}")


if __name__ == '__main__':
    unittest.main()
