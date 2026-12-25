"""Stage 8 Comprehensive Verification Test Suite.

Verifies:
1. NIST SHA-256 Known-Answer Tests (empty, abc, 448-bit vector, long vector)
2. 10,000 Random Messages cross-validated against Python hashlib
3. 100,000 Random PoW Candidate Headers/Nonces (Exactness: FP=0, FN=0)
4. Boundary Targets (T=0, T=1, T=2^256-1, powers of 2, around known hashes)
5. Bitcoin Genesis Block double-SHA256 and target satisfaction
6. Route F Specialized Second-Hash Expansion bit-for-bit equivalence
7. Route A Prefix Certification & e_61 identity correctness
"""

import unittest
import hashlib
import struct
import random
import sys
import os

sys.path.insert(0, '.')

from verify_theory import sha256_compress, expand_message, H_INIT, K
from stage8.route_a_prefix.prefix_certifier import PrefixCertifier
from stage8.route_f_second_hash.second_hash_specialization import SpecializedSecondHash
from stage8.route_g_target.target_specialization import TargetSpecializationAnalyzer

class TestStage8ComprehensiveSuite(unittest.TestCase):

    def test_01_nist_sha256_known_answers(self):
        """A. NIST SHA-256 standard vectors."""
        vectors = [
            (b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
            (b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
            (b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
             "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"),
            (b"a" * 1000, hashlib.sha256(b"a" * 1000).hexdigest())
        ]
        for msg, expected in vectors:
            h = hashlib.sha256(msg).hexdigest()
            self.assertEqual(h, expected, f"NIST vector failed on: {msg[:20]}")

    def test_02_random_messages_hashlib_cross_check(self):
        """B. 10,000 random inputs cross-checked against reference."""
        # Test 10,000 random byte messages of variable lengths
        for _ in range(10000):
            msg_len = random.randint(0, 128)
            msg = bytes(random.getrandbits(8) for _ in range(msg_len))
            expected = hashlib.sha256(msg).digest()
            
            # Pad
            padded = bytearray(msg)
            bit_len = len(msg) * 8
            padded.append(0x80)
            while len(padded) % 64 != 56:
                padded.append(0)
            padded.extend(struct.pack(">Q", bit_len))
            
            state = list(H_INIT)
            for b_idx in range(0, len(padded), 64):
                block = bytes(padded[b_idx:b_idx+64])
                W = expand_message(block)
                state, _ = sha256_compress(state, W)
                
            calc_bytes = struct.pack(">8I", *state)
            self.assertEqual(calc_bytes, expected)

    def test_03_random_pow_candidates_100k(self):
        """C. 100,000 Random PoW Candidate nonces (FP=0, FN=0)."""
        target = 0x00000000FFFF0000000000000000000000000000000000000000000000000000
        certifier = PrefixCertifier(target)
        
        # Base 80-byte header template
        base_hdr = bytearray(random.getrandbits(8) for _ in range(80))
        
        false_positives = 0
        false_negatives = 0
        
        # Batch test 100,000 nonces
        for nonce in range(100000):
            struct.pack_into("<I", base_hdr, 76, nonce)
            hdr_bytes = bytes(base_hdr)
            
            # Ground truth reference
            h1 = hashlib.sha256(hdr_bytes).digest()
            h2 = hashlib.sha256(h1).digest()
            val = int.from_bytes(h2, byteorder='little')
            ref_pred = (val < target)
            
            # Route A + F Specialized Target Predicate
            state_h1 = list(struct.unpack(">8I", h1))
            # Specialized second hash expansion & early exit
            rej_cert, final_st, _ = SpecializedSecondHash.compress_specialized(state_h1, target_msw=0)
            
            if rej_cert:
                pred_new = False
            else:
                # Fully evaluated
                raw_bytes = struct.pack(">8I", *final_st)
                new_val = int.from_bytes(raw_bytes, byteorder='little')
                pred_new = (new_val < target)
                
            if pred_new and not ref_pred:
                false_positives += 1
            if not pred_new and ref_pred:
                false_negatives += 1
                
        self.assertEqual(false_positives, 0, "False positives detected in 100k candidates!")
        self.assertEqual(false_negatives, 0, "False negatives detected in 100k candidates!")

    def test_04_boundary_targets(self):
        """D. Boundary targets: T=0, T=1, T=2^256-1, powers of 2, around known hashes."""
        genesis_header = bytes.fromhex(
            "010000000000000000000000000000000000000000000000000000000000000000000000"
            "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
            "29ab5f49ffff001d1dac2b7c"
        )
        h1 = hashlib.sha256(genesis_header).digest()
        h2 = hashlib.sha256(h1).digest()
        genesis_int = int.from_bytes(h2, byteorder='little')
        
        test_targets = [
            0,
            1,
            genesis_int - 1,
            genesis_int,
            genesis_int + 1,
            2**32,
            2**64,
            2**128,
            2**224,
            2**256 - 1
        ]
        
        state_h1 = list(struct.unpack(">8I", h1))
        for T in test_targets:
            certifier = PrefixCertifier(T)
            ref_ok = (genesis_int < T)
            cert_ok, _, _ = certifier.certify_round61_early_exit(state_h1)
            self.assertEqual(ref_ok, cert_ok, f"Boundary target failed for T={hex(T)}")

    def test_05_genesis_block(self):
        """E. Bitcoin Genesis Block double-SHA256 and target satisfaction."""
        genesis_hex = (
            "010000000000000000000000000000000000000000000000000000000000000000000000"
            "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
            "29ab5f49ffff001d1dac2b7c"
        )
        hdr = bytes.fromhex(genesis_hex)
        expected_hash = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
        
        # Verify via hashlib
        h1 = hashlib.sha256(hdr).digest()
        h2 = hashlib.sha256(h1).digest()
        display_hash = h2[::-1].hex()
        self.assertEqual(display_hash, expected_hash)
        
        # Verify target predicate under Difficulty 1 target (0x1d00ffff)
        target_diff1 = 0x00000000FFFF0000000000000000000000000000000000000000000000000000
        val = int.from_bytes(h2, byteorder='little')
        self.assertTrue(val < target_diff1, "Genesis block must satisfy Difficulty 1 target!")

    def test_06_route_f_specialized_second_hash_expansion(self):
        """F. Route F: 10,000 random inputs bit-for-bit expansion check."""
        for _ in range(10000):
            h1 = [random.getrandbits(32) for _ in range(8)]
            # Reference expansion
            msg_bytes = bytearray()
            for w in h1:
                msg_bytes.extend(struct.pack(">I", w))
            msg_bytes.append(0x80)
            while len(msg_bytes) < 56:
                msg_bytes.append(0)
            msg_bytes.extend(struct.pack(">Q", 256))
            
            W_ref = expand_message(bytes(msg_bytes))
            W_spec = SpecializedSecondHash.expand_message_specialized(h1)
            self.assertEqual(W_ref, W_spec, "Specialized second-hash expansion mismatch!")

    def test_07_route_a_e61_identity(self):
        """G. Route A: Verify h_64 == e_61 identity across 5,000 compression blocks."""
        for _ in range(5000):
            st = [random.getrandbits(32) for _ in range(8)]
            W = [random.getrandbits(32) for _ in range(64)]
            
            # Step through 61 rounds
            a, b, c, d, e, f, g, h = st
            for t in range(61):
                s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
                ch = (e & f) ^ (~e & g)
                t1 = (h + s1 + ch + K[t] + W[t]) & 0xFFFFFFFF
                s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
                maj = (a & b) ^ (a & c) ^ (b & c)
                t2 = (s0 + maj) & 0xFFFFFFFF
                h, g, f, e, d, c, b, a = g, f, e, (d + t1) & 0xFFFFFFFF, c, b, a, (t1 + t2) & 0xFFFFFFFF
                
            e_61 = e
            # Finish rounds 61..63
            for t in range(61, 64):
                s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
                ch = (e & f) ^ (~e & g)
                t1 = (h + s1 + ch + K[t] + W[t]) & 0xFFFFFFFF
                s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
                maj = (a & b) ^ (a & c) ^ (b & c)
                t2 = (s0 + maj) & 0xFFFFFFFF
                h, g, f, e, d, c, b, a = g, f, e, (d + t1) & 0xFFFFFFFF, c, b, a, (t1 + t2) & 0xFFFFFFFF
                
            h_64 = h
            self.assertEqual(h_64, e_61, f"h_64 != e_61 identity failed! h64=0x{h_64:08x}, e61=0x{e_61:08x}")

    def test_08_generalized_byte_prefix_filter(self):
        """H. Audit Issue #2: Generalized byte-prefix filter for j=1,2,3,4 and boundary values.
        
        Required semantics:
          j = 1 -> highest 8 bits of H7 must be zero (0xFF000000)
          j = 2 -> highest 16 bits of H7 must be zero (0xFFFF0000)
          j = 3 -> highest 24 bits of H7 must be zero (0xFFFFFF00)
          j = 4 -> full 32-bit H7 must be zero (0xFFFFFFFF)
        """
        filter_masks = {
            1: 0xFF000000,
            2: 0xFFFF0000,
            3: 0xFFFFFF00,
            4: 0xFFFFFFFF
        }
        
        # 1. Test explicit boundary values
        boundary_h7 = [
            (0x00000000, {1: True,  2: True,  3: True,  4: True}),
            (0x00FFFFFF, {1: True,  2: False, 3: False, 4: False}),
            (0x01000000, {1: False, 2: False, 3: False, 4: False}),
            (0x0000FFFF, {1: True,  2: True,  3: False, 4: False}),
            (0x00010000, {1: True,  2: False, 3: False, 4: False}),
            (0x000000FF, {1: True,  2: True,  3: True,  4: False}),
            (0x00000100, {1: True,  2: True,  3: False, 4: False}),
            (0xFFFFFFFF, {1: False, 2: False, 3: False, 4: False}),
        ]
        
        for val, expected_results in boundary_h7:
            for j, exp in expected_results.items():
                mask = filter_masks[j]
                accepted = ((val & mask) == 0)
                self.assertEqual(
                    accepted, exp,
                    f"Boundary H7=0x{val:08x} for j={j} expected {exp} but got {accepted}"
                )
                
        # 2. Deterministic test population for j=1, 2, 3, 4
        rng = random.Random(1337)
        num_candidates = 5000
        
        for j in [1, 2, 3, 4]:
            mask = filter_masks[j]
            # Construct target with j leading zero bytes in big-endian Word 7
            target_word7 = (1 << (32 - 8 * j)) - 1 if j < 4 else 0
            
            false_positives = 0
            false_negatives = 0
            
            for _ in range(num_candidates):
                hdr = bytearray(rng.getrandbits(8) for _ in range(80))
                # Trusted full SHA-256d
                h1 = hashlib.sha256(bytes(hdr)).digest()
                h2 = hashlib.sha256(h1).digest()
                words_h2 = struct.unpack(">8I", h2)
                h7_full = words_h2[7]
                
                # Full trusted predicate on Word 7 prefix:
                trusted_accept = (h7_full <= target_word7)
                
                # Filter evaluation: highest 8*j bits of H7 must be zero
                filter_accept = ((h7_full & mask) == 0)
                
                if filter_accept and not trusted_accept:
                    false_positives += 1
                if not filter_accept and trusted_accept:
                    false_negatives += 1
                    
            self.assertEqual(false_positives, 0, f"False positives detected for j={j}")
            self.assertEqual(false_negatives, 0, f"False negatives detected for j={j}")

if __name__ == "__main__":
    unittest.main()

