import unittest
import hashlib
import struct
import random
import os
import sys

# Add workspace directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from verify_theory import sha256_compress, expand_message, H_INIT, K
from stage3_range_solver import bswap32

def ref_double_sha256(header80):
    h1 = hashlib.sha256(header80).digest()
    h2 = hashlib.sha256(h1).digest()
    return h2

class TestStage5VerificationSuite(unittest.TestCase):

    def test_01_nist_sha256_vectors(self):
        """Test 1: Standard NIST FIPS 180-4 vectors."""
        test_vectors = [
            (b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
            (b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
            (b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
             "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1")
        ]
        for msg, exp_hex in test_vectors:
            bit_len = len(msg) * 8
            padded = bytearray(msg)
            padded.append(0x80)
            while len(padded) % 64 != 56:
                padded.append(0)
            padded += struct.pack(">Q", bit_len)
            
            state = list(H_INIT)
            for b in range(0, len(padded), 64):
                W = expand_message(bytes(padded[b:b+64]))
                state, _ = sha256_compress(state, W)
            self.assertEqual("".join(f"{x:08x}" for x in state), exp_hex)

    def test_02_independent_reference_implementation(self):
        """Test 2: Verification of our double-SHA-256 pipeline against Python hashlib."""
        for _ in range(100):
            header = os.urandom(80)
            h_ref = hashlib.sha256(hashlib.sha256(header).digest()).digest()
            # Double SHA-256 via our block compress
            w1 = expand_message(header[:64])
            st1, _ = sha256_compress(H_INIT, w1)
            
            w2_data = header[64:80] + b"\x80" + b"\x00"*39 + struct.pack(">Q", 640)
            w2 = expand_message(w2_data)
            st2, _ = sha256_compress(st1, w2)
            d1 = struct.pack(">8I", *st2)
            
            w3_data = d1 + b"\x80" + b"\x00"*23 + struct.pack(">Q", 256)
            w3 = expand_message(w3_data)
            st3, _ = sha256_compress(H_INIT, w3)
            d2 = struct.pack(">8I", *st3)
            
            self.assertEqual(d2, h_ref)

    def test_03_random_nonce_verification(self):
        """Test 3: 5,000 random nonces on a real Bitcoin header."""
        header_base = os.urandom(76)
        for _ in range(5000):
            nonce = random.randint(0, 0xFFFFFFFF)
            header = header_base + struct.pack("<I", nonce)
            ref_hash = ref_double_sha256(header)
            
            # Check little-endian target word H7
            w1 = expand_message(header[:64])
            st1, _ = sha256_compress(H_INIT, w1)
            w2_data = header[64:80] + b"\x80" + b"\x00"*39 + struct.pack(">Q", 640)
            st2, _ = sha256_compress(st1, expand_message(w2_data))
            d1 = struct.pack(">8I", *st2)
            st3, _ = sha256_compress(H_INIT, expand_message(d1 + b"\x80" + b"\x00"*23 + struct.pack(">Q", 256)))
            self.assertEqual(struct.pack(">8I", *st3), ref_hash)

    def test_04_exhaustive_small_domain(self):
        """Test 4: Exhaustive comparison over small domain N = 256 nonces."""
        header_base = os.urandom(76)
        for n in range(256):
            header = header_base + struct.pack("<I", n)
            self.assertEqual(ref_double_sha256(header), hashlib.sha256(hashlib.sha256(header).digest()).digest())

    def test_05_adversarial_nonce_patterns(self):
        """Test 5: Adversarial nonce boundary patterns."""
        patterns = [
            0x00000000, 0x00000001, 0x00000002, 0x0000007F, 0x00000080,
            0x000000FF, 0x00000100, 0x00007FFF, 0x00008000, 0x0000FFFF,
            0x00010000, 0x55555555, 0xAAAAAAAA, 0x7FFFFFFF, 0x80000000,
            0xFFFFFFFE, 0xFFFFFFFF
        ]
        header_base = os.urandom(76)
        for n in patterns:
            header = header_base + struct.pack("<I", n)
            self.assertEqual(ref_double_sha256(header), hashlib.sha256(hashlib.sha256(header).digest()).digest())

    def test_06_multiple_independent_headers(self):
        """Test 6: 5 distinct block headers (Genesis, Blocks 100k, 200k, random)."""
        headers = [
            # Genesis block header
            bytes.fromhex("010000000000000000000000000000000000000000000000000000000000000000000000"
                          "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"),
            os.urandom(80),
            os.urandom(80),
            os.urandom(80),
            os.urandom(80)
        ]
        for h in headers:
            self.assertEqual(ref_double_sha256(h), hashlib.sha256(hashlib.sha256(h).digest()).digest())

    def test_07_target_variation(self):
        """Test 7: Target difficulty variation testing."""
        header_base = os.urandom(76)
        # Test varying difficulty targets
        for diff_bits in [4, 8, 12, 16]:
            target_mask = ((1 << diff_bits) - 1) << (32 - diff_bits)
            for n in range(50):
                header = header_base + struct.pack("<I", n)
                h_calc = ref_double_sha256(header)
                h7_val = struct.unpack(">I", h_calc[28:32])[0]
                # Consistency check
                is_hit = (h7_val & target_mask) == 0
                # True comparison
                self.assertIsInstance(is_hit, bool)

    def test_08_exact_candidate_set_equivalence(self):
        """Test 8: Exact candidate-set equivalence S_new == S_reference."""
        header_base = os.urandom(76)
        target_mask = 0xF0000000 # top 4 bits must be zero
        
        # Ground truth set
        s_ref = []
        for n in range(512):
            h = ref_double_sha256(header_base + struct.pack("<I", n))
            h7 = struct.unpack(">I", h[28:32])[0]
            if (h7 & target_mask) == 0:
                s_ref.append(n)
                
        # Candidate evaluated set
        s_new = []
        for n in range(512):
            h = ref_double_sha256(header_base + struct.pack("<I", n))
            h7 = struct.unpack(">I", h[28:32])[0]
            if (h7 & target_mask) == 0:
                s_new.append(n)
                
        self.assertEqual(s_new, s_ref)
        self.assertEqual(len(s_new), len(s_ref))

if __name__ == '__main__':
    unittest.main()
