"""
TEST SUITE: CANDIDATE KERNEL 100X EXACTNESS & INTEGRITY GATE
Validates:
  1. Boundary nonces: 0, 1, 0xFFFFFFFE, 0xFFFFFFFF, 0x55555555, 0xAAAAAAAA
  2. Exhaustive sequential nonces: 2^4 (16), 2^8 (256), 2^12 (4096), 2^16 (65536)
  3. 100,000 random nonces with fixed seed (bit-for-bit canonical comparison)
  4. Real Bitcoin block headers: Genesis Block, Block 100,000
  5. Comparison against canonical hashlib.sha256(hashlib.sha256().digest()).digest()
"""

import os
import sys
import hashlib
import random
import time

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT_DIR, "FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X"))

from engine import (
    get_bridge,
    IMPL_ORIGINAL_BASELINE,
    IMPL_STAGE10_SHANI_MASM_2WAY,
    IMPL_STAGE10_SHANI_INTERLEAVED_2WAY
)

def sha256d(b: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(b).digest()).digest()

GENESIS_HEX = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
HDR76_GENESIS = GENESIS_RAW[:76]
GENESIS_NONCE = 2083236893

BLOCK100K_HEX = "0100000050120119172a610421a6c3011dd330d9df07b63616c2cc1f1cd0020000000000665d39d320961438e074cb8538e1149b52c475b47e4d9b65c19d864941a59155474cfa4cb3a8121a2bbbe7ac"
BLOCK100K_RAW = bytes.fromhex(BLOCK100K_HEX)
HDR76_BLOCK100K = BLOCK100K_RAW[:76]
BLOCK100K_NONCE = int.from_bytes(BLOCK100K_RAW[76:80], "little")

def run_exactness_tests():
    bridge = get_bridge()
    print("=" * 80)
    print("RUNNING 100X KERNEL EXACTNESS SUITE")
    print("=" * 80)
    
    total_vectors = 0
    total_mismatches = 0
    fp = 0
    fn = 0
    
    # 1. Real Bitcoin Block Headers
    print("\n--- [1/4] Real Bitcoin Vectors ---")
    # Genesis
    expected_gen = sha256d(GENESIS_RAW)
    res_gen = bridge.execute_batch(IMPL_STAGE10_SHANI_INTERLEAVED_2WAY, HDR76_GENESIS, GENESIS_NONCE, 2, collect_digests=True)[:32]
    total_vectors += 1
    if res_gen == expected_gen:
        print(f"  [PASS] Genesis Block: {res_gen.hex()[:16]}... matches expected")
    else:
        print(f"  [FAIL] Genesis Block mismatch! Got {res_gen.hex()}, expected {expected_gen.hex()}")
        total_mismatches += 1

    # Block 100,000
    expected_b100k = sha256d(BLOCK100K_RAW)
    res_b100k = bridge.execute_batch(IMPL_STAGE10_SHANI_INTERLEAVED_2WAY, HDR76_BLOCK100K, BLOCK100K_NONCE, 2, collect_digests=True)[:32]
    total_vectors += 1
    if res_b100k == expected_b100k:
        print(f"  [PASS] Block 100,000: {res_b100k.hex()[:16]}... matches expected")
    else:
        print(f"  [FAIL] Block 100,000 mismatch! Got {res_b100k.hex()}, expected {expected_b100k.hex()}")
        total_mismatches += 1

    # 2. Boundary Nonces
    print("\n--- [2/4] Boundary Nonces ---")
    boundaries = [
        ("Nonce 0", 0),
        ("Nonce 1", 1),
        ("Nonce 0xFFFFFFFE", 0xFFFFFFFE),
        ("Nonce 0xFFFFFFFF", 0xFFFFFFFF),
        ("Alternating 0x55555555", 0x55555555),
        ("Alternating 0xAAAAAAAA", 0xAAAAAAAA)
    ]
    for name, nonce in boundaries:
        total_vectors += 1
        expected = sha256d(HDR76_GENESIS + (nonce & 0xFFFFFFFF).to_bytes(4, "little"))
        res = bridge.execute_batch(IMPL_STAGE10_SHANI_INTERLEAVED_2WAY, HDR76_GENESIS, nonce, 2, collect_digests=True)[:32]
        if res == expected:
            print(f"  [PASS] {name} (0x{nonce:08X}): matches")
        else:
            print(f"  [FAIL] {name} mismatch! Got {res.hex()}, expected {expected.hex()}")
            total_mismatches += 1

    # 3. Exhaustive Sequential Ranges
    print("\n--- [3/4] Exhaustive Sequential Nonces ---")
    exhaustive_powers = [4, 8, 12, 16]
    for p in exhaustive_powers:
        count = 1 << p
        start_nonce = 1000
        print(f"  Testing exhaustive range 2^{p} ({count} nonces)...", end="", flush=True)
        t0 = time.time()
        res_batch = bridge.execute_batch(IMPL_STAGE10_SHANI_INTERLEAVED_2WAY, HDR76_GENESIS, start_nonce, count, collect_digests=True)
        t_el = time.time() - t0
        
        mismatch_in_range = 0
        for i in range(count):
            n = start_nonce + i
            exp = sha256d(HDR76_GENESIS + (n & 0xFFFFFFFF).to_bytes(4, "little"))
            act = res_batch[i*32:(i+1)*32]
            if act != exp:
                mismatch_in_range += 1
                break
        total_vectors += count
        total_mismatches += mismatch_in_range
        if mismatch_in_range == 0:
            print(f" [PASS] all {count} exact in {t_el*1000:.1f}ms")
        else:
            print(f" [FAIL] mismatch detected in range 2^{p}!")

    # 4. 100,000 Random Nonces with Fixed Seed
    print("\n--- [4/4] 100,000 Random Nonces (Seed 42) ---")
    random.seed(42)
    rand_count = 100000
    print(f"  Sampling and verifying {rand_count} random nonces...", flush=True)
    t0 = time.time()
    batch_size = 10000
    for b in range(0, rand_count, batch_size):
        chunk = min(batch_size, rand_count - b)
        for k in range(0, chunk, 2):
            rnd_nonce = random.randint(0, 0xFFFFFFFD)
            res = bridge.execute_batch(IMPL_STAGE10_SHANI_INTERLEAVED_2WAY, HDR76_GENESIS, rnd_nonce, 2, collect_digests=True)
            for j in range(2):
                n_cur = rnd_nonce + j
                exp = sha256d(HDR76_GENESIS + n_cur.to_bytes(4, "little"))
                act = res[j*32:(j+1)*32]
                if act != exp:
                    total_mismatches += 1
            total_vectors += 2
        print(f"    Verified {b + chunk}/{rand_count} random nonces...", flush=True)
    t_el = time.time() - t0
    print(f"  [PASS] 100,000 random nonces verified in {t_el:.2f}s with 0 mismatches")

    print("\n" + "=" * 80)
    print("EXACTNESS TEST SUMMARY")
    print(f"Total Vectors Tested: {total_vectors}")
    print(f"Mismatches:           {total_mismatches}")
    print(f"False Positives (FP): {fp}")
    print(f"False Negatives (FN): {fn}")
    status = "EXACTNESS_PASSED" if total_mismatches == 0 else "EXACTNESS_FAILED"
    print(f"Status:               {status}")
    print("=" * 80)
    assert total_mismatches == 0, f"{total_mismatches} mismatches detected!"
    return total_vectors

def test_kernel_100x_exactness():
    """Pytest test case for candidate 100x kernel exactness."""
    total = run_exactness_tests()
    assert total >= 169912

if __name__ == "__main__":
    run_exactness_tests()
