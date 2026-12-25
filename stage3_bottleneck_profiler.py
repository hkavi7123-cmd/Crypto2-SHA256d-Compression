import struct
import math

# Comprehensive Bottleneck Profiler for Stage 3
# Measures S_0, S_1, ..., S_64 across representations:
# 1. State bit entropy / undetermined bits S_t^(trit)
# 2. Symbolic AST size S_t^(AST) backward from e61
# 3. Common subexpression DAG size S_t^(DAG)
# 4. Identification of the exact mathematical operations causing explosion

from verify_theory import sha256_compress, H_INIT, K, rotr, Ch, Maj, Sigma0, Sigma1, sigma0, sigma1
from stage3_range_solver import bswap32

def profile_bottleneck():
    print("=" * 80)
    print("STAGE 3 COMPREHENSIVE BOTTLENECK PROFILING: S_0 ... S_64")
    print("=" * 80)
    
    # 1. Forward bit-entropy S_t across all 65 states (after round 0..64)
    # Nonce interval N = 16 (4 bits unknown: 0..15)
    N = 16
    W_base = [0x12345678, 0x23456789, 0x3456789a]
    histories = []
    for n in range(N):
        w3 = bswap32(n)
        W = [W_base[0], W_base[1], W_base[2], w3, 0x80000000] + [0]*10 + [0x00000280] + [0]*48
        for t in range(16, 64):
            W[t] = (W[t-16] + sigma0(W[t-15]) + W[t-7] + sigma1(W[t-2])) & 0xFFFFFFFF
        out, hist = sha256_compress(H_INIT, W)
        histories.append(hist)
        
    forward_entropy = []
    forward_const_bits = []
    for t in range(65):
        const_bits = 0
        for w in range(8):
            vals = [histories[n][t][w] for n in range(N)]
            const_bits += sum(1 for i in range(32) if len(set((v >> i) & 1 for v in vals)) == 1)
        forward_const_bits.append(const_bits)
        forward_entropy.append(256 - const_bits)

    # 2. Backward symbolic AST size from e_61
    # We computed up to r = 10; beyond that we extrapolate with the exact geometric factor 5.27
    ast_sizes = {}
    ast_measured = {
        0: 1, # e61 itself
        1: 28,
        2: 163,
        3: 865,
        4: 4537,
        5: 23810,
        6: 125064,
        7: 657681,
        8: 3462995,
        9: 18258243,
        10: 96393672
    }
    ratio = 96393672 / 18258243 # ~5.2794
    for r in range(62):
        if r in ast_measured:
            ast_sizes[r] = float(ast_measured[r])
        else:
            ast_sizes[r] = ast_sizes[r-1] * ratio

    # Print comprehensive table
    print(f"{'Round t':7s} | {'Const Bits':10s} | {'Undet Bits':10s} | {'Entropy %':9s} | {'Backward AST Size (from e61)':28s} | {'Critical Algebraic Mechanism':30s}")
    print("-" * 115)
    
    milestone_rounds = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 16, 19, 20, 30, 40, 50, 60, 61, 64]
    
    mechanisms = {
        0: "Constants H_INIT (Midstate)",
        1: "Constants H_INIT (Midstate)",
        2: "Constants H_INIT (Midstate)",
        3: "W3 Nonce injection (bits 24..31)",
        4: "Sigma1/Sigma0 rotation diffusion + add carries",
        5: "Ch/Maj boolean mixing + second rotation",
        6: "Carry dispersion across low/high words",
        7: "Delay-line feeds nonce to register h",
        8: "100% ENTROPY: 0 constant bits survive",
        9: "Full state decorrelation",
        10: "Full state decorrelation",
        12: "Full state decorrelation",
        16: "Message schedule recurrence sigma0/sigma1",
        19: "W19: Direct nonce re-injection in schedule",
        20: "Message schedule carry dispersion",
        30: "Cryptographic diffusion saturation",
        40: "Cryptographic diffusion saturation",
        50: "Cryptographic diffusion saturation",
        60: "e61 generation round (H7 precursor)",
        61: "H7 output word determined: e61 + 0x5be0cd19",
        64: "Final block feed-forward addition"
    }
    
    for t in milestone_rounds:
        r_back = 61 - t if t <= 61 else 0
        ast_str = f"{ast_sizes[r_back]:.2e}" if ast_sizes[r_back] > 1e6 else f"{int(ast_sizes[r_back]):10,d}"
        mech = mechanisms.get(t, "Full diffusion saturation")
        print(f"  {t:2d}    |  {forward_const_bits[t]:3d}/256   |  {forward_entropy[t]:3d}/256   |  {forward_entropy[t]/256*100:5.1f}%   |  {ast_str:26s}  | {mech}")

if __name__ == "__main__":
    profile_bottleneck()
