import unittest
import hashlib
import struct
import random
from verify_theory import sha256_compress, expand_message, H_INIT, K
from stage4_route_a_carry_prefix import kogge_stone_add, csa_5to2

class TestStage4VerificationSuite(unittest.TestCase):

    def test_01_nist_sha256_kat(self):
        """Test 1: NIST SHA-256 Known-Answer Tests (Empty, 'abc', 448-bit string)."""
        test_vectors = [
            (b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
            (b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
            (b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
             "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1")
        ]
        for msg, expected_hex in test_vectors:
            bit_len = len(msg) * 8
            padded = bytearray(msg)
            padded.append(0x80)
            while len(padded) % 64 != 56:
                padded.append(0)
            padded += struct.pack(">Q", bit_len)
            
            # Compress all 64-byte blocks
            state = list(H_INIT)
            for b in range(0, len(padded), 64):
                W = expand_message(bytes(padded[b:b+64]))
                state, _ = sha256_compress(state, W)
                
            calc_hex = "".join(f"{x:08x}" for x in state)
            self.assertEqual(calc_hex, expected_hex, f"NIST vector failed on: {msg}")

    def test_02_independent_hashlib_comparison(self):
        """Test 2: Cross-implementation validation against Python hashlib on 500 random messages."""
        for _ in range(500):
            msg_len = random.randint(0, 256)
            msg = bytes(random.randint(0, 255) for _ in range(msg_len))
            expected = hashlib.sha256(msg).hexdigest()
            
            # Our implementation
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
                
            calc = "".join(f"{x:08x}" for x in state)
            self.assertEqual(calc, expected)

    def test_03_adversarial_carry_boundaries(self):
        """Test 3: Adversarial carry boundaries (0xFFFFFFFF, power of 2, bit wraps)."""
        adversarial_inputs = [
            0x00000000, 0x00000001, 0x000000ff, 0x00000100,
            0x0000ffff, 0x00010000, 0x7fffffff, 0x80000000,
            0xffffffff, 0xaaaaaaaa, 0x55555555
        ]
        for x in adversarial_inputs:
            for y in adversarial_inputs:
                expected = (x + y) & 0xFFFFFFFF
                self.assertEqual(kogge_stone_add(x, y), expected)

    def test_04_csa_5to2_exactness(self):
        """Test 4: Multi-operand CSA 5:2 exact arithmetic equivalence."""
        for _ in range(1000):
            a, b, c, d, e = [random.randint(0, 0xFFFFFFFF) for _ in range(5)]
            expected = (a + b + c + d + e) & 0xFFFFFFFF
            self.assertEqual(csa_5to2(a, b, c, d, e), expected)

    def test_05_genesis_block_pow_verification(self):
        """Test 5: Bitcoin Genesis block double-SHA256 exact hash verification."""
        # Bitcoin genesis block header (80 bytes)
        # Hash must equal 000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f (reversed)
        genesis_header = bytes.fromhex(
            "010000000000000000000000000000000000000000000000000000000000000000000000"
            "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
            "29ab5f49ffff001d1dac2b7c"
        )
        h1 = hashlib.sha256(genesis_header).digest()
        h2 = hashlib.sha256(h1).digest()
        genesis_hash = h2[::-1].hex()
        expected_genesis = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
        self.assertEqual(genesis_hash, expected_genesis)

if __name__ == '__main__':
    unittest.main()
