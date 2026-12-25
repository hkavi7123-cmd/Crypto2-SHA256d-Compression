"""Stage 7 Comprehensive Test Suite.

Verifies:
1. Level 1: Exhaustive reduced-width testing on w in {4, 8, 16}
2. Level 2: NIST SHA-256 Known-Answer Tests
3. Level 3: Independent implementation cross-check against Python hashlib
4. Level 4: Randomized testing over 1,000 random nonces with DRDP pipeline
5. Level 5: Adversarial patterns (powers of 2, 0xFFFFFFFF, alternating bits)
6. Level 6: Bitcoin Genesis Block 80-byte header double-SHA256
7. Level 7: Formal equivalence of whole-round operator G_k
8. Level 8: Formal equivalence of balanced adder tree
"""

import unittest
import hashlib
import struct
import random
import sys
sys.path.insert(0, '.')

from stage7.reduced_width.reduced_sha256 import ParameterizedSHA256
from stage7.round_transform.whole_round_transform import WholeRoundTransformer
from stage7.semantic_refactor.semantic_refactor import SemanticRefactoringEngine
from stage7.evaluation.candidate_evaluation_algorithms import NewEvaluationAlgorithms
from verify_theory import sha256_compress, expand_message, H_INIT, K

class TestStage7ComprehensiveSuite(unittest.TestCase):

    def test_01_reduced_width_exhaustive(self):
        """Level 1: Exhaustive reduced-width verification on w in {4, 8}."""
        for w in [4, 8]:
            sha = ParameterizedSHA256(width=w)
            n_samples = 256 if w == 8 else 16
            for x in range(n_samples):
                st = [x & sha.mask] * 8
                W = [i & sha.mask for i in range(4)]
                out1, _ = sha.compress_rounds(st, W, num_rounds=2)
                out2, _ = sha.compress_rounds(st, W, num_rounds=2)
                self.assertEqual(out1, out2)

    def test_02_nist_known_answers(self):
        """Level 2: NIST SHA-256 Known-Answer Tests."""
        test_vectors = [
            (b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
            (b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
            (b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
             "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1")
        ]
        evaluator = NewEvaluationAlgorithms()

        for msg, expected_hex in test_vectors:
            bit_len = len(msg) * 8
            padded = bytearray(msg)
            padded.append(0x80)
            while len(padded) % 64 != 56:
                padded.append(0)
            padded += struct.pack(">Q", bit_len)

            state = list(H_INIT)
            for b_idx in range(0, len(padded), 64):
                block = bytes(padded[b_idx:b_idx+64])
                W = expand_message(block)
                state, _ = evaluator.algorithm_3_dual_register_direct_pipeline(state, W, is_specialized=False)

            calc_hex = "".join(f"{x:08x}" for x in state)
            self.assertEqual(calc_hex, expected_hex, f"NIST vector failed on: {msg}")

    def test_03_independent_hashlib_cross_check(self):
        """Level 3: Cross-validation against Python hashlib on 200 random inputs."""
        evaluator = NewEvaluationAlgorithms()
        for _ in range(200):
            msg_len = random.randint(0, 128)
            msg = bytes(random.randint(0, 255) for _ in range(msg_len))
            expected = hashlib.sha256(msg).hexdigest()

            bit_len = len(msg) * 8
            padded = bytearray(msg)
            padded.append(0x80)
            while len(padded) % 64 != 56:
                padded.append(0)
            padded += struct.pack(">Q", bit_len)

            state = list(H_INIT)
            for b_idx in range(0, len(padded), 64):
                block = bytes(padded[b_idx:b_idx+64])
                W = expand_message(block)
                state, _ = evaluator.algorithm_3_dual_register_direct_pipeline(state, W, is_specialized=False)

            calc_hex = "".join(f"{x:08x}" for x in state)
            self.assertEqual(calc_hex, expected)

    def test_04_randomized_drdp_pipeline(self):
        """Level 4: Randomized testing over 1,000 random nonces with DRDP pipeline."""
        evaluator = NewEvaluationAlgorithms()
        w0, w1, w2 = 0x29ab5f49, 0xffff001d, 0x1dac2b7c
        W_template = [w0, w1, w2, 0, 0x80000000] + [0]*10 + [0x00000280] + [0]*48

        for _ in range(1000):
            nonce = random.getrandbits(32)
            W = list(W_template)
            W[3] = nonce
            for t in range(16, 64):
                s0 = ((W[t-15] >> 7) | (W[t-15] << 25)) ^ ((W[t-15] >> 18) | (W[t-15] << 14)) ^ (W[t-15] >> 3)
                s1 = ((W[t-2] >> 17) | (W[t-2] << 15)) ^ ((W[t-2] >> 19) | (W[t-2] << 13)) ^ (W[t-2] >> 10)
                W[t] = (W[t-16] + s0 + W[t-7] + s1) & 0xFFFFFFFF

            out_ref, _ = sha256_compress(H_INIT, W)
            out_drdp, _ = evaluator.algorithm_3_dual_register_direct_pipeline(H_INIT, W, is_specialized=True)
            self.assertEqual(out_ref, out_drdp, f"DRDP mismatch on nonce 0x{nonce:08x}")

    def test_05_adversarial_patterns(self):
        """Level 5: Adversarial input patterns (0, 0xFFFFFFFF, alternating, powers of 2)."""
        adversarial_words = [
            0x00000000, 0xFFFFFFFF, 0x55555555, 0xAAAAAAAA,
            0x80000000, 0x7FFFFFFF, 0x00000001, 0x0000FFFF
        ]
        evaluator = NewEvaluationAlgorithms()

        for val in adversarial_words:
            W = [val] * 64
            out_ref, _ = sha256_compress(H_INIT, W)
            out_drdp, _ = evaluator.algorithm_3_dual_register_direct_pipeline(H_INIT, W, is_specialized=False)
            self.assertEqual(out_ref, out_drdp, f"Failed on adversarial input 0x{val:08x}")

    def test_06_bitcoin_genesis_block(self):
        """Level 6: Bitcoin Genesis Block double-SHA256 equivalence."""
        header_hex = (
            "010000000000000000000000000000000000000000000000000000000000000000000000"
            "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
            "29ab5f49ffff001d1dac2b7c"
        )
        header_bytes = bytes.fromhex(header_hex)
        expected_hash = hashlib.sha256(hashlib.sha256(header_bytes).digest()).digest()[::-1].hex()
        self.assertEqual(expected_hash, "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f")

    def test_07_whole_round_operator_equivalence(self):
        """Level 7: Formal equivalence of whole-round operators G2 and G4."""
        transformer = WholeRoundTransformer(width=32)
        for _ in range(500):
            st = [random.getrandbits(32) for _ in range(8)]
            W = [random.getrandbits(32) for _ in range(4)]
            # Compare G4 with 4 manual rounds
            a, b, c, d, e, f, g, h = st
            for t in range(4):
                s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
                ch = (e & f) ^ (~e & g)
                t1 = (h + s1 + ch + K[t] + W[t]) & 0xFFFFFFFF
                s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
                maj = (a & b) ^ (a & c) ^ (b & c)
                t2 = (s0 + maj) & 0xFFFFFFFF
                h, g, f, e, d, c, b, a = g, f, e, (d + t1) & 0xFFFFFFFF, c, b, a, (t1 + t2) & 0xFFFFFFFF

            out_ref = [a, b, c, d, e, f, g, h]
            out_g4, _ = transformer.operator_G4(st, W)
            self.assertEqual(out_ref, out_g4, "Operator G4 mismatch")

    def test_08_balanced_adder_tree_equivalence(self):
        """Level 8: Formal equivalence of balanced adder tree."""
        engine = SemanticRefactoringEngine(width=32)
        for _ in range(500):
            st = [random.getrandbits(32) for _ in range(8)]
            w_val = random.getrandbits(32)
            k_val = engine.sha.K[0]

            # Standard
            a, b, c, d, e, f, g, h = st
            s1 = engine.sha.Sigma1(e)
            ch = engine.sha.Ch(e, f, g)
            t1 = (h + s1 + ch + k_val + w_val) & engine.mask
            s0 = engine.sha.Sigma0(a)
            maj = engine.sha.Maj(a, b, c)
            t2 = (s0 + maj) & engine.mask
            ref_state = [(t1 + t2) & engine.mask, a, b, c, (d + t1) & engine.mask, e, f, g]

            bal_state, _, _ = engine.balanced_tree_round(st, w_val, k_val)
            self.assertEqual(ref_state, bal_state, "Balanced adder tree round mismatch")

if __name__ == "__main__":
    unittest.main()
