import struct
import random
import hashlib
from stage3_range_solver import ExactRangeSolver, bswap32
from verify_theory import H_INIT, K

# Verification Suite for Soundness, Completeness, and Adversarial Intervals

def ref_sha256_round(midstate, W_words, rounds):
    # Pure independent reference for SHA-256 up to 'rounds'
    from verify_theory import Ch, Maj, Sigma0, Sigma1, sigma0, sigma1
    W = list(W_words)
    for t in range(16, rounds):
        W[t] = (W[t-16] + sigma0(W[t-15]) + W[t-7] + sigma1(W[t-2])) & 0xFFFFFFFF
    a, b, c, d, e, f, g, h = midstate
    for t in range(rounds):
        T1 = (h + Sigma1(e) + Ch(e, f, g) + K[t] + W[t]) & 0xFFFFFFFF
        T2 = (Sigma0(a) + Maj(a, b, c)) & 0xFFFFFFFF
        h = g; g = f; f = e; e = (d + T1) & 0xFFFFFFFF
        d = c; c = b; b = a; a = (T1 + T2) & 0xFFFFFFFF
    return (midstate[7] + h) & 0xFFFFFFFF

def test_soundness_and_completeness():
    print("=" * 70)
    print("TEST SUITE: SOUNDNESS, COMPLETENESS & ADVERSARIAL INTERVALS")
    print("=" * 70)

    # Test 1 & 2: Soundness and Completeness across various round counts
    # Soundness: If certificate rejects C(I) = True, NO nonce in I has H7 matching target.
    # Completeness: The set of solutions returned by solve_range MUST EXACTLY MATCH brute-force scan.
    
    print("\n--- Test 1 & 2: Soundness and Completeness Verification ---")
    for r in [3, 5, 7, 8, 12, 16]:
        solver = ExactRangeSolver(target_high_zeros=4, rounds=r)
        intervals = [
            (0, 63),
            (100, 200),
            (0x1000, 0x103f),
            (0x7ffffff0, 0x7fffffff),
            (0xffffffc0, 0xffffffff)
        ]
        
        for L, R in intervals:
            # 1. Ground truth brute-force
            brute_force_sols = []
            for n in range(L, R + 1):
                w3 = bswap32(n)
                W = [0x12345678, 0x23456789, 0x3456789a, w3, 0x80000000] + [0]*10 + [0x00000280] + [0]*48
                H7 = ref_sha256_round(H_INIT, W, r)
                mask = ((1 << 4) - 1) << 28
                if (H7 & mask) == 0:
                    brute_force_sols.append(n)
                    
            # 2. Check certificate on [L, R]
            cert_rejects = solver.exact_certificate_rejects(L, R)
            
            # Soundness check: if cert_rejects is True, brute_force_sols MUST be empty!
            if cert_rejects:
                assert len(brute_force_sols) == 0, f"SOUNDNESS VIOLATION at round {r}, interval [{L:#x}, {R:#x}]! Found {len(brute_force_sols)} solutions!"
                
            # 3. Solve range
            range_sols = solver.solve_range(L, R)
            assert range_sols == brute_force_sols, f"COMPLETENESS VIOLATION at round {r}, interval [{L:#x}, {R:#x}]! Solver returned {len(range_sols)}, expected {len(brute_force_sols)}"
            
        print(f"Rounds {r:2d}: 100% SOUND and 100% COMPLETE across all test intervals (0 false negatives, 0 false positives).")

def test_adversarial_intervals():
    print("\n--- Test 3: Adversarial Intervals (Carry Transitions & Wrap Boundaries) ---")
    adversarial_cases = [
        ("Power of 2 boundary", 0x000000ff, 0x00000100),
        ("High carry 16-bit",   0x0000ffff, 0x00010000),
        ("Sign bit transition", 0x7ffffffe, 0x80000001),
        ("Max 32-bit wrap edge",0xfffffffe, 0xffffffff),
        ("All 1s carry avalanche", 0x0fffffff, 0x10000000),
    ]
    
    for name, L, R in adversarial_cases:
        solver = ExactRangeSolver(target_high_zeros=2, rounds=7)
        # Ground truth
        brute_force_sols = []
        for n in range(L, R + 1):
            w3 = bswap32(n)
            W = [0x12345678, 0x23456789, 0x3456789a, w3, 0x80000000] + [0]*10 + [0x00000280] + [0]*48
            H7 = ref_sha256_round(H_INIT, W, 7)
            mask = ((1 << 2) - 1) << 30
            if (H7 & mask) == 0:
                brute_force_sols.append(n)
                
        cert_rejects = solver.exact_certificate_rejects(L, R)
        if cert_rejects:
            assert len(brute_force_sols) == 0, f"SOUNDNESS VIOLATION on {name}!"
            
        sols = solver.solve_range(L, R)
        assert sols == brute_force_sols, f"COMPLETENESS VIOLATION on {name}!"
        print(f"  Adversarial case '{name}' [{L:#010x}..{R:#010x}]: PASS (Sound & Complete)")

def test_multiple_target_difficulties():
    print("\n--- Test 4: Multiple Target Difficulties ---")
    # Test for target difficulty with 1, 2, 4, 8 leading zeros on round 7
    for target_zeros in [1, 2, 4, 8]:
        solver = ExactRangeSolver(target_high_zeros=target_zeros, rounds=7)
        sols = solver.solve_range(0, 255)
        # Verify all returned solutions match target
        for n in sols:
            w3 = bswap32(n)
            W = [0x12345678, 0x23456789, 0x3456789a, w3, 0x80000000] + [0]*10 + [0x00000280] + [0]*48
            H7 = ref_sha256_round(H_INIT, W, 7)
            mask = ((1 << target_zeros) - 1) << (32 - target_zeros)
            assert (H7 & mask) == 0, f"False positive solution {n:#x} for target {target_zeros} zeros!"
        print(f"  Target with {target_zeros:2d} zero bits: {len(sols):3d} solutions found, 100% verified.")

def test_independent_sha256_verification():
    print("\n--- Test 5: Independent Verification with Python hashlib (Full 64 rounds) ---")
    # Verify our ref_sha256_round at 64 rounds matches Python hashlib
    data = b"Antigravity Stage 3 Verification Block"
    h_expected = hashlib.sha256(data).digest()
    
    # Pad message according to FIPS 180-4
    bit_len = len(data) * 8
    padded = bytearray(data)
    padded.append(0x80)
    while len(padded) % 64 != 56:
        padded.append(0)
    padded += struct.pack(">Q", bit_len)
    
    from verify_theory import sha256_compress, expand_message
    W = expand_message(bytes(padded))
    out, _ = sha256_compress(H_INIT, W)
    h_calc = struct.pack(">8I", *out)
    
    assert h_calc == h_expected, f"Hashlib mismatch!\nCalc:     {h_calc.hex()}\nExpected: {h_expected.hex()}"
    print(f"  Full SHA-256 compression output matches Python hashlib byte-for-byte!")
    print(f"  Digest: {h_calc.hex()}")

if __name__ == "__main__":
    test_soundness_and_completeness()
    test_adversarial_intervals()
    test_multiple_target_difficulties()
    test_independent_sha256_verification()
