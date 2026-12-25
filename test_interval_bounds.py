# Experiment: Test Interval Arithmetic Propagation through SHA-256 Rounds
import struct

def rotr(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF

def test_interval_expansion():
    print("--- Testing Interval Bound Expansion Across SHA-256 Operations ---")
    
    # Test 1: Single ROTR on interval [0, N-1]
    for width in [16, 256, 65536]:
        vals = [rotr(x, 6) for x in range(width)]
        min_v = min(vals)
        max_v = max(vals)
        span = max_v - min_v + 1
        print(f"Input interval [0, {width-1}] (width {width}):")
        print(f"  After ROTR^6: min=0x{min_v:08x}, max=0x{max_v:08x}, span={span} ({span / 2**32 * 100:.2f}% of full 32-bit space)")

    # Test 2: In Round 4, what is the range of e_4, Sigma1(e_4), Ch(e_4) for interval [L, R]
    print("\n--- Testing Round 4 Range Expansion for Nonce Interval [0, 255] ---")
    K_E = 0x510e527f # example constant
    e4_vals = [(n + K_E) & 0xFFFFFFFF for n in range(256)]
    min_e4, max_e4 = min(e4_vals), max(e4_vals)
    print(f"e4: span = {max_e4 - min_e4 + 1}")

    def Sigma1(x):
        return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)

    s1_vals = [Sigma1(x) for x in e4_vals]
    min_s1, max_s1 = min(s1_vals), max(s1_vals)
    print(f"Sigma1(e4): min=0x{min_s1:08x}, max=0x{max_s1:08x}, span={max_s1 - min_s1 + 1} ({ (max_s1 - min_s1 + 1)/2**32*100:.2f}%)")

if __name__ == "__main__":
    test_interval_expansion()
