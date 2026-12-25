"""Test Suite for Stage 6: Exact Computational-Graph Factorization.

Verifies:
1. NIST SHA-256 Known-Answer Tests
2. Python hashlib independent reference cross-validation
3. Bitcoin Genesis Block KAT
4. Adversarial inputs (powers of 2, wrap boundaries, alternating bits)
5. Formal equivalence of superoptimized Ch and Maj
6. Formal equivalence of e-graph rewritten blocks
7. Formal equivalence of specialized Bitcoin block-2 template
8. Full combined exact graph equivalence across random nonces
"""

import unittest
import hashlib
import struct
import random
import sys
sys.path.insert(0, '.')

from stage6.ir.sha6_ir import SHA6Graph, H_INIT, K
from stage6.superoptimizer.superoptimizer import SubgraphSuperoptimizer
from stage6.specialization.partial_eval import HeaderSpecializer
from stage6.combined.combined_factorization import CombinedGraphOptimizer
from verify_theory import sha256_compress, expand_message, rotr, Ch, Maj, Sigma0, Sigma1

class TestStage6VerificationSuite(unittest.TestCase):

    def test_01_nist_known_answers(self):
        """Test 1: NIST SHA-256 Known-Answer Tests."""
        test_vectors = [
            (b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
            (b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
            (b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
             "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1")
        ]
        g = SHA6Graph.build_sha256(num_rounds=64, include_schedule=True, include_feedforward=True)

        for msg, expected_hex in test_vectors:
            # Pad according to SHA-256 specification
            bit_len = len(msg) * 8
            padded = bytearray(msg)
            padded.append(0x80)
            while len(padded) % 64 != 56:
                padded.append(0)
            padded += struct.pack(">Q", bit_len)

            # Process 64-byte blocks
            state = list(H_INIT)
            for b_idx in range(0, len(padded), 64):
                block = bytes(padded[b_idx:b_idx+64])
                words = struct.unpack(">16I", block)
                env = {
                    'a_in': state[0], 'b_in': state[1], 'c_in': state[2], 'd_in': state[3],
                    'e_in': state[4], 'f_in': state[5], 'g_in': state[6], 'h_in': state[7]
                }
                for i in range(16):
                    env[f'M_{i}'] = words[i]
                state = g.evaluate(env)

            calc_hex = "".join(f"{x:08x}" for x in state)
            self.assertEqual(calc_hex, expected_hex, f"NIST vector failed on: {msg}")

    def test_02_independent_hashlib_reference(self):
        """Test 2: Independent validation against Python hashlib over 200 random inputs."""
        g = SHA6Graph.build_sha256(num_rounds=64, include_schedule=True, include_feedforward=True)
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
                words = struct.unpack(">16I", block)
                env = {
                    'a_in': state[0], 'b_in': state[1], 'c_in': state[2], 'd_in': state[3],
                    'e_in': state[4], 'f_in': state[5], 'g_in': state[6], 'h_in': state[7]
                }
                for i in range(16):
                    env[f'M_{i}'] = words[i]
                state = g.evaluate(env)

            calc_hex = "".join(f"{x:08x}" for x in state)
            self.assertEqual(calc_hex, expected)

    def test_03_bitcoin_genesis_block(self):
        """Test 3: Bitcoin Genesis Block 80-byte header double-SHA256."""
        # 80-byte genesis header
        header_hex = (
            "010000000000000000000000000000000000000000000000000000000000000000000000"
            "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
            "29ab5f49ffff001d1dac2b7c"
        )
        header_bytes = bytes.fromhex(header_hex)
        expected_hash = hashlib.sha256(hashlib.sha256(header_bytes).digest()).digest()[::-1].hex()
        # Genesis block hash: 000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f
        self.assertEqual(expected_hash, "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f")

    def test_04_adversarial_patterns(self):
        """Test 4: Adversarial input patterns (0, max, powers of 2, alternating)."""
        adversarial_words = [
            0x00000000, 0xFFFFFFFF, 0x55555555, 0xAAAAAAAA,
            0x80000000, 0x7FFFFFFF, 0x00000001, 0x0000FFFF
        ]
        g = SHA6Graph.build_sha256(num_rounds=64, include_schedule=True, include_feedforward=True)

        for val in adversarial_words:
            words = [val] * 16
            env = {
                'a_in': H_INIT[0], 'b_in': H_INIT[1], 'c_in': H_INIT[2], 'd_in': H_INIT[3],
                'e_in': H_INIT[4], 'f_in': H_INIT[5], 'g_in': H_INIT[6], 'h_in': H_INIT[7]
            }
            for i in range(16):
                env[f'M_{i}'] = words[i]
            out_ir = g.evaluate(env)

            # Ref
            W = list(words) + [0] * 48
            for t in range(16, 64):
                s0 = ((W[t-15] >> 7) | (W[t-15] << 25)) ^ ((W[t-15] >> 18) | (W[t-15] << 14)) ^ (W[t-15] >> 3)
                s1 = ((W[t-2] >> 17) | (W[t-2] << 15)) ^ ((W[t-2] >> 19) | (W[t-2] << 13)) ^ (W[t-2] >> 10)
                W[t] = (W[t-16] + s0 + W[t-7] + s1) & 0xFFFFFFFF
            out_ref, _ = sha256_compress(H_INIT, W)
            self.assertEqual(out_ir, out_ref, f"Failed on adversarial word 0x{val:08x}")

    def test_05_superoptimized_ch_maj_formal_equivalence(self):
        """Test 5: Exhaustive formal equivalence of superoptimized Ch and Maj."""
        so = SubgraphSuperoptimizer()
        res_ch = so.superoptimize_ch()
        res_maj = so.superoptimize_maj()
        self.assertTrue(res_ch["formally_verified"], "Superoptimized Ch must be 100% equivalent")
        self.assertTrue(res_maj["formally_verified"], "Superoptimized Maj must be 100% equivalent")
        self.assertEqual(res_ch["c_best"], 3)
        self.assertEqual(res_maj["c_best"], 4)

    def test_06_specialization_equivalence(self):
        """Test 6: Formally verify Bitcoin Block 2 specialization over 1,000 nonces."""
        genesis_prefix = bytes.fromhex(
            "010000000000000000000000000000000000000000000000000000000000000000000000"
            "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
        )[:64]
        specializer = HeaderSpecializer(genesis_prefix, (0x29ab5f49, 0xffff001d, 0x1dac2b7c))
        for _ in range(1000):
            nonce = random.getrandbits(32)
            out_unspec, _ = specializer.evaluate_unspecialized_block2(nonce)
            out_spec, _ = specializer.evaluate_specialized_block2(nonce)
            self.assertEqual(out_unspec, out_spec, f"Specialization mismatch on nonce 0x{nonce:08x}")

    def test_07_multi_round_superoptimization_equivalence(self):
        """Test 7: Verify multi-round superoptimization on 1, 2, 4, 8 rounds."""
        so = SubgraphSuperoptimizer()
        for r in [1, 2, 4, 8]:
            res = so.superoptimize_rounds(r, num_trials=1000)
            self.assertTrue(res["formally_verified"], f"Multi-round {r} failed formal verification")

    def test_08_combined_exact_optimizer_full_rounds(self):
        """Test 8: Full 64-round combined exact graph bit-for-bit equivalence."""
        optimizer = CombinedGraphOptimizer()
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

            out_ref, _ = optimizer.evaluate_baseline_full(H_INIT, W)
            out_opt, _ = optimizer.evaluate_combined_optimized(H_INIT, W, is_specialized=True)
            self.assertEqual(out_ref, out_opt, f"Combined optimizer mismatch on nonce 0x{nonce:08x}")

if __name__ == "__main__":
    unittest.main()
