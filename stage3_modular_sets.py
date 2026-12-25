import struct
import random

# Investigation of Candidate A: Modular Congruence Sets
# Can constraints of the form x = a (mod 2^k) survive SHA-256 operations?

def rotr(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF

def Sigma1(x):
    return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)

def analyze_modular_congruence():
    print("=" * 70)
    print("EXPERIMENT 1: MODULAR CONGRUENCE SETS UNDER ROTATION AND XOR")
    print("=" * 70)
    
    # Suppose x is constrained mod 2^k, i.e., x mod 2^k = a.
    # What are the possible values of Sigma1(x) mod 2^k?
    # For k in [1..16], let's measure the image size:
    # |{ Sigma1(x) mod 2^k : x mod 2^k == a }| / 2^k
    
    for k in [1, 2, 4, 8, 12, 16]:
        mod = 1 << k
        a = 0 # Assume x = 0 (mod 2^k), i.e., k low bits are zero
        
        # Sample over all possible high bits (bits k..31)
        # For large (32-k), sample 10000 points
        num_samples = min(1 << (32 - k), 20000)
        
        image_mod_k = set()
        for i in range(num_samples):
            if (32 - k) <= 15:
                high = i
            else:
                high = random.randint(0, (1 << (32 - k)) - 1)
            x = (high << k) | a
            val_mod_k = Sigma1(x) & (mod - 1)
            image_mod_k.add(val_mod_k)
            if len(image_mod_k) == mod:
                break
                
        fraction = len(image_mod_k) / mod
        print(f"k = {k:2d} (mod 2^{k:2d} = {mod:5d}): Input |S| = 1 residue -> Image |Sigma1(S) mod 2^k| = {len(image_mod_k)} / {mod} ({fraction * 100.0:6.2f}%)")

def analyze_difference_bounds():
    print("\n" + "=" * 70)
    print("EXPERIMENT 2: DIFFERENCE-BOUND PROPAGATION (MODULAR VS XOR)")
    print("=" * 70)
    
    # Nonce interval I = [n, n + Delta].
    # In modular difference: Delta_x = (n1 - n2) mod 2^32.
    # What happens to modular difference under Sigma1 and Addition?
    
    for delta in [1, 2, 4, 16, 256]:
        # Sample random base nonces x, compute y = (x + delta) mod 2^32
        diffs_mod = set()
        diffs_xor = set()
        trials = 10000
        for _ in range(trials):
            x = random.randint(0, 0xFFFFFFFF)
            y = (x + delta) & 0xFFFFFFFF
            sx = Sigma1(x)
            sy = Sigma1(y)
            diffs_mod.add((sy - sx) & 0xFFFFFFFF)
            diffs_xor.add(sx ^ sy)
            
        print(f"Input modular delta = {delta:3d} (1 fixed diff): After 1 Sigma1, unique modular diffs: {len(diffs_mod):5d} / {trials}, unique XOR diffs: {len(diffs_xor):5d} / {trials}")

if __name__ == "__main__":
    analyze_modular_congruence()
    analyze_difference_bounds()
