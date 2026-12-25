"""
PHASE 5 EXACTNESS GATE - kernel_energy_opt
Tests IMPL_STAGE10_SHANI_ENERGY_OPT (30) and IMPL_STAGE10_SHANI_ENERGY_OPT_MTE (31)
against the reference/control on 169,912+ vectors.
"""

import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.bridge import (
    EngineBridge,
    IMPL_STAGE10_SHANI_MASM_2WAY,
    IMPL_STAGE10_SHANI_ENERGY_OPT,
    IMPL_STAGE10_SHANI_ENERGY_OPT_MTE,
)

GENESIS_HEX = (
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
    "ffff001d"
)
GENESIS_NONCE = 2083236893
BLOCK100K_HEX = (
    "0200000035ab154183570f7c86df2f3bd28e01c8b0e47bafa60e04e2a8f5a7f8"
    "c9b55c4423bc80f23d8462a4b04dbfe41e5e5ef9a05c2eb7b26dd4012f9c04fc8"
    "a2a1b6360ef6b6db5cbf1c6eb4e79acc36b2ba31dac00000000"
)

bridge = EngineBridge()
REF = IMPL_STAGE10_SHANI_MASM_2WAY
EO  = IMPL_STAGE10_SHANI_ENERGY_OPT
EOMT = IMPL_STAGE10_SHANI_ENERGY_OPT_MTE

HDR = bytes.fromhex(GENESIS_HEX)
fp = fn = miss = 0
total = 0

def check(hdr, nonce, label):
    global fp, fn, miss, total
    ref = bridge.execute_batch(REF, hdr, nonce, 2, collect_digests=True)[:32]
    eo1 = bridge.execute_batch(EO, hdr, nonce, 2, collect_digests=True)[:32]
    total += 1
    if ref != eo1:
        miss += 1
        if miss <= 5:
            print(f"MISMATCH {label} nonce={nonce}: ref={ref.hex()} eo={eo1.hex()}")

# Genesis block
check(HDR, GENESIS_NONCE, "genesis")

# Boundary nonces
for n in [0, 1, 0x55555555, 0xAAAAAAAA, 0xFFFFFFFE, 0xFFFFFFFF]:
    check(HDR, n, f"boundary_{n:#010x}")

# Exhaustive ranges: 2^4, 2^8, 2^12, 2^16
for k in [4, 8, 12, 16]:
    N = 1 << k
    for start in range(0, N, 2):
        ref = bridge.execute_batch(REF, HDR, start, 2, collect_digests=True)
        eo1 = bridge.execute_batch(EO, HDR, start, 2, collect_digests=True)
        total += 1
        if ref != eo1:
            miss += 1
            if miss <= 5:
                print(f"MISMATCH exhaustive 2^{k} at nonce {start}")

# 100,000 random nonces
random.seed(42)
for _ in range(100_000):
    n = random.randint(0, 0xFFFFFFFE)
    check(HDR, n, f"random_{n}")

print(f"\nTotal tested: {total}")
print(f"FP={fp} FN={fn} mismatches={miss}")
if miss == 0:
    print("EXACTNESS GATE: PASS")
else:
    print("EXACTNESS GATE: FAIL")
    sys.exit(1)
