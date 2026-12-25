"""Tests for Nonce Sequence and Block Generation."""

import unittest
from stage13.src.nonce.nonce_sequence import NonceSequenceGenerator
from stage13.src.nonce.nonce_blocks import NonceBlock


class TestNonceSequence(unittest.TestCase):

    def test_sequential_generation(self):
        seq = NonceSequenceGenerator.sequential(10, 5)
        self.assertEqual(seq, [10, 11, 12, 13, 14])

    def test_sequential_wrap(self):
        seq = NonceSequenceGenerator.sequential(0xFFFFFFFF, 3)
        self.assertEqual(seq, [0xFFFFFFFF, 0, 1])

    def test_stride_generation(self):
        seq = NonceSequenceGenerator.stride(100, 4, 10)
        self.assertEqual(seq, [100, 110, 120, 130])

    def test_gray_code_uniqueness(self):
        gray = NonceSequenceGenerator.gray_code(0, 4)
        self.assertEqual(len(gray), 16)
        self.assertEqual(len(set(gray)), 16)
        # Verify adjacent differ by 1 bit
        for i in range(15):
            diff = gray[i] ^ gray[i + 1]
            self.assertEqual(bin(diff).count('1'), 1)

    def test_boundary_cases(self):
        boundaries = NonceSequenceGenerator.boundary_cases()
        self.assertIn(0, boundaries)
        self.assertIn(0xFFFFFFFF, boundaries)
        self.assertIn(0x80000000, boundaries)

    def test_nonce_block_alignment(self):
        block = NonceBlock(k=4, base=17)  # 17 should align to 16
        self.assertEqual(block.base, 16)
        self.assertEqual(block.size, 16)
        self.assertEqual(block.get_nonce(0), 16)
        self.assertEqual(block.get_nonce(15), 31)

    def test_nonce_block_invariance(self):
        block = NonceBlock(k=8, base=256)
        prof = block.bit_invariance_profile()
        self.assertEqual(prof["constant_bits"], 24)
        self.assertEqual(prof["variable_bits"], 8)


if __name__ == '__main__':
    unittest.main()
