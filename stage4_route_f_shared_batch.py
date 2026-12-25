import numpy as np

# Route F: Shared Computation Across Related Inputs (Batch Scaling)
# Evaluates exact shared subexpression reuse across N related inputs in Bitcoin PoW

def analyze_route_f():
    print("=" * 80)
    print("ROUTE F: SHARED COMPUTATION ACROSS RELATED INPUTS (BATCH SCALING)")
    print("=" * 80)
    
    # In Bitcoin Block 2:
    # W0, W1, W2 are constant across nonces.
    # W3 varies with nonce n.
    # W4..W15 are constant.
    # Total operations per single-nonce evaluation:
    # Message schedule: 48 words x 11 ops = 528 ops
    # Round compression: 64 rounds x 24 ops = 1,536 ops
    # Feed-forward: 8 ops
    # Total per hash = 2,072 ops.
    
    # Precomputable (shared) operations that are identical across ALL nonces:
    # 1. Rounds 0, 1, 2 compression: 3 x 24 = 72 ops
    # 2. Schedule words W16, W17: 2 x 11 = 22 ops
    # 3. Schedule terms involving only constants:
    #    sigma0(W4..W15), sigma1(W4..W15) = ~12 ops
    # Total shared operations across the entire batch: C_shared_const = 72 + 22 + 12 = 106 ops.
    
    # Nonce-dependent operations that MUST be evaluated for EVERY nonce:
    # C_nonce_dep = 2,072 - 106 = 1,966 ops.
    
    # Total cost for N nonces:
    # C_batch(N) = C_shared_const + N * C_nonce_dep = 106 + 1,966 * N
    # Unshared baseline: C_baseline(N) = 2,072 * N
    # Speedup: G_shared(N) = (2,072 * N) / (106 + 1,966 * N)
    
    print(f"{'Batch Size N':14s} | {'Baseline Ops':16s} | {'Shared Batch Ops':18s} | {'Gain G_shared':14s}")
    print("-" * 75)
    
    for p in [1, 2, 4, 8, 10, 15, 20, 25, 30]:
        N = 1 << p
        c_base = 2072 * N
        c_shared = 106 + 1966 * N
        g_shared = c_base / c_shared
        print(f"  2^{p:2d} ({N:10,d}) |  {c_base:14,d}  |   {c_shared:16,d}  |   {g_shared:8.5f}x")
        
    g_asymptotic = 2072.0 / 1966.0
    print(f"\nAsymptotic Batch Gain (N -> infinity): {g_asymptotic:.5f}x  (+{ (g_asymptotic - 1.0)*100:.2f}%)")
    
    print("\nCategorized Reduction Breakdown:")
    print("  A. Single-Input Speedup:        1.0000x (0 reduction for solitary hash)")
    print("  B. Batch/Shared Speedup:        1.0539x (max theoretical precompute sharing)")
    print("  C. Search-Space Pruning:        1.0000x (0 reduction on 64 rounds, Stage 3)")
    print("  Total Combined Gain:            1.0539x")
    print(f"  Deficit to 10^9 Target:         {1e9 / g_asymptotic:.2e}x (9 orders of magnitude)")

if __name__ == "__main__":
    analyze_route_f()
