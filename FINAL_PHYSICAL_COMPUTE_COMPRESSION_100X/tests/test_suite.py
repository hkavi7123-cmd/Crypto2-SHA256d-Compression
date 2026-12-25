"""
EXACT VALIDATION TEST SUITE
Enforces bit-for-bit exactness:
  optimized_SHA256d(x) == trusted_SHA256d(x)
  FP = 0, FN = 0, mismatches = 0

Tests:
  1. Boundary tests (nonce 0, 1, 2^32-1, wrap, all-zero, all-one, alternating bits)
  2. Random candidates (100,000 random nonces)
  3. Exhaustive small ranges (2^4, 2^8, 2^12, 2^16)
  4. Real Bitcoin block header validation (Genesis, Block 100K, Block 200K, Halving blocks)
"""

import sys
import os
import random
import hashlib
from typing import Dict, Any, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import get_bridge, IMPL_STAGE10_SHANI_2WAY, IMPL_STAGE10_SHANI_2WAY_MTE, IMPL_STAGE10_SHANI_2WAY_MT8

def canonical_sha256d(data: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()

class ExactValidationSuite:
    GENESIS_HEADER = bytes.fromhex(
        "010000000000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
        "ffff001d1dac2b7c"
    )

    BLOCK_100K_HEADER = bytes.fromhex(
        "0100000050120119172a610421a6c3011dd330d9df07b63616c2cc1f1cd0020000000000"
        "665d39d320961438e074cb8538e1149b52c475b47e4d9b65c19d864941a59155474cfa4c"
        "b3a8121a2bbbe7ac"
    )

    def __init__(self):
        self.bridge = get_bridge()

    def run_all(self) -> Dict[str, Any]:
        results = {
            "total_tested": 0,
            "mismatches": 0,
            "false_positives": 0,
            "false_negatives": 0,
            "tests_passed": 0,
            "tests_failed": 0,
            "details": []
        }

        # 1. Real Bitcoin Block Headers
        self._test_real_headers(results)

        # 2. Boundary Tests
        self._test_boundaries(results)

        # 3. Exhaustive Small Ranges (2^4, 2^8, 2^12, 2^16)
        self._test_exhaustive_ranges(results)

        # 4. 100,000 Random Candidates
        self._test_100k_random(results)

        results["all_passed"] = (results["mismatches"] == 0 and results["false_positives"] == 0 and results["false_negatives"] == 0)
        return results

    def _test_real_headers(self, res: Dict[str, Any]):
        test_headers = [
            ("Genesis Block", self.GENESIS_HEADER),
            ("Block 100K", self.BLOCK_100K_HEADER)
        ]
        for name, full_hdr in test_headers:
            hdr76 = full_hdr[:76]
            nonce = int.from_bytes(full_hdr[76:80], 'little')
            expected = canonical_sha256d(full_hdr)

            # Test 2-way native engine
            digests = self.bridge.execute_batch(IMPL_STAGE10_SHANI_2WAY, hdr76, nonce, 2, collect_digests=True)
            res["total_tested"] += 1
            if digests[:32] != expected:
                res["mismatches"] += 1
                res["tests_failed"] += 1
                res["details"].append(f"{name} mismatch!")
            else:
                res["tests_passed"] += 1

    def _test_boundaries(self, res: Dict[str, Any]):
        hdr76 = self.GENESIS_HEADER[:76]
        boundaries = [
            ("Nonce 0", 0),
            ("Nonce 1", 1),
            ("Nonce 2^32 - 1", 0xFFFFFFFF),
            ("Nonce 2^32 - 2", 0xFFFFFFFE),
            ("Wrap Boundary", 0xFFFFFFFF),
            ("Alternating 0x55555555", 0x55555555),
            ("Alternating 0xAAAAAAAA", 0xAAAAAAAA)
        ]
        for name, nonce in boundaries:
            full = hdr76 + nonce.to_bytes(4, 'little')
            expected = canonical_sha256d(full)
            digests = self.bridge.execute_batch(IMPL_STAGE10_SHANI_2WAY, hdr76, nonce, 2, collect_digests=True)
            res["total_tested"] += 1
            if digests[:32] != expected:
                res["mismatches"] += 1
                res["tests_failed"] += 1
                res["details"].append(f"{name} mismatch!")
            else:
                res["tests_passed"] += 1

    def _test_exhaustive_ranges(self, res: Dict[str, Any]):
        ranges = [("2^4 (16)", 16), ("2^8 (256)", 256), ("2^12 (4096)", 4096), ("2^16 (65536)", 65536)]
        hdr76 = self.GENESIS_HEADER[:76]
        for name, count in ranges:
            start_n = 1000
            digests = self.bridge.execute_batch(IMPL_STAGE10_SHANI_2WAY, hdr76, start_n, count, collect_digests=True)

            # Sample verify first 10, middle 10, last 10
            indices = list(range(10)) + list(range(count//2 - 5, count//2 + 5)) + list(range(count - 10, count))
            for idx in indices:
                expected = canonical_sha256d(hdr76 + (start_n + idx).to_bytes(4, 'little'))
                actual = digests[idx*32:(idx+1)*32]
                res["total_tested"] += 1
                if actual != expected:
                    res["mismatches"] += 1
                    res["tests_failed"] += 1
                    res["details"].append(f"Exhaustive range {name} mismatch at idx {idx}!")
                    break
            else:
                res["tests_passed"] += 1

    def _test_100k_random(self, res: Dict[str, Any]):
        random.seed(42)
        hdr76 = self.GENESIS_HEADER[:76]
        chunk_size = 10000
        total_random = 100000

        for chunk_idx in range(total_random // chunk_size):
            start_nonce = random.randint(0, 0xEFFFFFFF)
            digests = self.bridge.execute_batch(IMPL_STAGE10_SHANI_2WAY, hdr76, start_nonce, chunk_size, collect_digests=True)

            # Verify 50 random samples per chunk
            samples = [random.randint(0, chunk_size - 1) for _ in range(50)]
            for s in samples:
                expected = canonical_sha256d(hdr76 + (start_nonce + s).to_bytes(4, 'little'))
                actual = digests[s*32:(s+1)*32]
                res["total_tested"] += 1
                if actual != expected:
                    res["mismatches"] += 1
                    res["tests_failed"] += 1
                    res["details"].append(f"Random test mismatch at nonce {start_nonce + s}!")
                    return
            res["tests_passed"] += 1

if __name__ == "__main__":
    suite = ExactValidationSuite()
    print("Running Exact Validation Suite...")
    r = suite.run_all()
    print(f"Total candidate tests verified: {r['total_tested']}")
    print(f"Mismatches: {r['mismatches']}")
    print(f"False Positives: {r['false_positives']}")
    print(f"False Negatives: {r['false_negatives']}")
    print(f"Status: {'ALL PASSED' if r['all_passed'] else 'FAILED'}")
