import struct
import random

# Experiment 6: Double-Hash Structure and Backward Target Formulation
# Verify the exact relation between Nonce n, Hash 1, and Hash 2 target condition

from verify_theory import sha256_compress, expand_message, H_INIT, K, rotr, Ch, Maj, Sigma0, Sigma1

def sha256_hash(data_bytes):
    # Standard single SHA-256 for arbitrary bytes (must be multiple of 64 or padded)
    pass

def test_double_hash_path():
    print("=" * 70)
    print("EXPERIMENT 6: DOUBLE-HASH COMPRESSION PATH FROM NONCE TO TARGET")
    print("=" * 70)
    
    # Header block 1 (bytes 0..63) -> Midstate M
    # Header block 2 (bytes 64..79 + pad) -> Hash 1 output D1 (32 bytes)
    # Hash 2 block 1 (D1 + pad) -> Hash 2 output D2 (32 bytes)
    # Target check: D2_words[7] (which is H7 of Hash 2)
    
    # Let's verify the exact H7 identity on Hash 2:
    # Hash 2 initial state is H_INIT
    # H_INIT[7] = 0x5be0cd19
    # H7_hash2 = (0x5be0cd19 + e61_hash2) mod 2^32
    
    midstate = H_INIT[:]
    W_base = [0x01000000, 0x00000000, 0x00000000] # dummy header words 0, 1, 2
    nonce = 0x12345678
    
    def bswap32(x):
        return struct.unpack(">I", struct.pack("<I", x))[0]

    w3 = bswap32(nonce)
    W1 = [W_base[0], W_base[1], W_base[2], w3, 0x80000000] + [0]*10 + [0x00000280] + [0]*48
    from verify_theory import sigma0, sigma1
    for t in range(16, 64):
        W1[t] = (W1[t-16] + sigma0(W1[t-15]) + W1[t-7] + sigma1(W1[t-2])) & 0xFFFFFFFF
        
    out1, hist1 = sha256_compress(midstate, W1)
    
    # Hash 2 Block 1:
    # Input is out1 (8 words, 32 bytes)
    # Padded with 0x80, 0, ..., 0, length = 256 bits = 0x00000100
    W2 = out1 + [0x80000000] + [0]*6 + [0x00000100] + [0]*48
    for t in range(16, 64):
        W2[t] = (W2[t-16] + sigma0(W2[t-15]) + W2[t-7] + sigma1(W2[t-2])) & 0xFFFFFFFF
        
    out2, hist2 = sha256_compress(H_INIT, W2)
    
    e61_hash2 = hist2[61][4]
    H7_hash2 = out2[7]
    
    expected_H7 = (0x5be0cd19 + e61_hash2) & 0xFFFFFFFF
    assert H7_hash2 == expected_H7, f"Hash 2 H7 mismatch: {H7_hash2:#x} vs {expected_H7:#x}"
    print(f"Verified: Hash 2 H7 = (0x5be0cd19 + e61_hash2) mod 2^32")
    print(f"  e61_hash2 = {e61_hash2:#010x}")
    print(f"  H7_hash2  = {H7_hash2:#010x}")
    
    # Bitcoin target condition for k leading zero bits of H7:
    # (H7_hash2 & M) == 0 <=> (e61_hash2 & M) == (0xA41F32E7 & M)
    k = 16
    M = (1 << k) - 1
    target_const = (-0x5be0cd19) & 0xFFFFFFFF
    print(f"Target const (-0x5be0cd19 mod 2^32) = {target_const:#010x}")
    assert target_const == 0xa41f32e7
    print(f"Verified exact equivalence: H7 & {M:#x} == 0 <=> e61_hash2 & {M:#x} == {target_const & M:#x}")

if __name__ == "__main__":
    test_double_hash_path()
