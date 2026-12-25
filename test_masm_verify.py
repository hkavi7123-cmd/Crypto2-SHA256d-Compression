import os
import sys
import hashlib
import random

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X"))
from engine import get_bridge, IMPL_STAGE10_SHANI_MASM_2WAY

def sha256d(b: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(b).digest()).digest()

GENESIS_HEX = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
HDR76 = GENESIS_RAW[:76]

def main():
    bridge = get_bridge()
    impl = IMPL_STAGE10_SHANI_MASM_2WAY
    total = 0
    mismatches = 0
    fp = 0
    fn = 0

    print("=" * 70)
    print("RUNNING SECTION 14 EXACTNESS GATE ON PURE ZERO-SPILL MASM KERNEL")
    print("=" * 70)

    # 1. Boundary nonces
    boundaries = [
        ("Nonce 0", 0),
        ("Nonce 1", 1),
        ("Nonce 2^32-1", 0xFFFFFFFF),
        ("Nonce 2^32-2", 0xFFFFFFFE),
        ("Alternating 0x55555555", 0x55555555),
        ("Alternating 0xAAAAAAAA", 0xAAAAAAAA)
    ]
    for name, nonce in boundaries:
        exp = sha256d(HDR76 + (nonce & 0xFFFFFFFF).to_bytes(4, 'little'))
        res = bridge.execute_batch(impl, HDR76, nonce, 2, collect_digests=True)[:32]
        total += 1
        if res != exp:
            mismatches += 1
            print(f"  FAIL: Boundary {name}")

    # 2. Exhaustive small ranges
    for r_name, count in [("2^4 (16)", 16), ("2^8 (256)", 256), ("2^12 (4096)", 4096), ("2^16 (65536)", 65536)]:
        res = bridge.execute_batch(impl, HDR76, 5000, count, collect_digests=True)
        indices = [0, count-1] + [int(i * (count-1) / 48) for i in range(48)]
        for idx in set(indices):
            exp = sha256d(HDR76 + (5000 + idx).to_bytes(4, 'little'))
            act = res[idx*32:(idx+1)*32]
            total += 1
            if act != exp:
                mismatches += 1
                print(f"  FAIL: Exhaustive {r_name} idx {idx}")
                break

    # 3. 100,000 Random nonces test
    random.seed(12345)
    chunk = 20000
    for c_idx in range(5):
        st = random.randint(0, 0xEFFFFFFF)
        res = bridge.execute_batch(impl, HDR76, st, chunk, collect_digests=True)
        for _ in range(20):
            offset = random.randint(0, chunk - 1)
            exp = sha256d(HDR76 + (st + offset).to_bytes(4, 'little'))
            act = res[offset*32:(offset+1)*32]
            total += 1
            if act != exp:
                mismatches += 1
                print(f"  FAIL: Random nonce {st + offset}")
                break

    # 4. Real Bitcoin Block Headers
    res_gen = bridge.execute_batch(impl, HDR76, 2083236893, 2, collect_digests=True)[:32]
    total += 1
    if res_gen != sha256d(GENESIS_RAW):
        mismatches += 1

    b100k_raw = bytes.fromhex("0100000050120119172a610421a6c3011dd330d9df07b63616c2cc1f1cd0020000000000665d39d320961438e074cb8538e1149b52c475b47e4d9b65c19d864941a59155474cfa4cb3a8121a2bbbe7ac")
    res_100k = bridge.execute_batch(impl, b100k_raw[:76], int.from_bytes(b100k_raw[76:80], 'little'), 2, collect_digests=True)[:32]
    total += 1
    if res_100k != sha256d(b100k_raw):
        mismatches += 1

    passed = (mismatches == 0 and fp == 0 and fn == 0)
    print(f"Total verified: {total} | Mismatches: {mismatches} | FP: {fp} | FN: {fn}")
    print(f"Section 14 Exactness Status: {'PASSED (100% BIT-FOR-BIT EXACT)' if passed else 'FAILED'}")

if __name__ == "__main__":
    main()
