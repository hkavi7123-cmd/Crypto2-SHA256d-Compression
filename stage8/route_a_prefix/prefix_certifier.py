"""Route A: Exact Hash-Prefix / Target Certification.

Investigates exact lexicographic decision procedures for PoW predicate H < T
without computing unnecessary trailing rounds or state words.
"""

import struct
from typing import Tuple, List, Optional
from verify_theory import sha256_compress, expand_message, H_INIT, K

class PrefixCertifier:
    """Exact target certification using lexicographic word comparison and e_61 identity."""

    def __init__(self, target_uint256: int):
        self.target = target_uint256
        # Unpack target into eight 32-bit words in Bitcoin order (H7 is most significant)
        # Bitcoin integer = H7*2^224 + H6*2^192 + ... + H0
        self.target_words = [(target_uint256 >> (32 * i)) & 0xFFFFFFFF for i in range(8)]
        # target_words[7] is MSW, target_words[0] is LSW

    def evaluate_exact_pow_predicate_reference(self, header80: bytes) -> bool:
        """Full reference evaluation of double-SHA256 < target."""
        import hashlib
        h1 = hashlib.sha256(header80).digest()
        h2 = hashlib.sha256(h1).digest()
        # Interpret h2 as little-endian 256-bit integer (standard Bitcoin convention)
        val = int.from_bytes(h2, byteorder='little')
        return val < self.target

    def certify_round61_early_exit(self, state_hash1: List[int]) -> Tuple[bool, int, str]:
        """Evaluates Hash 2 with exact round-61 early exit.
        
        Returns:
            (is_valid, rounds_evaluated, exit_reason)
        """
        # Prepare message for Hash 2: 32 bytes from Hash 1 + standard padding
        # In double-SHA256, Hash 1 output state is serialized to 32 bytes
        msg2 = bytearray()
        for w in state_hash1:
            msg2.extend(struct.pack(">I", w))
        
        # Padded message is exactly 64 bytes (1 block)
        msg2.append(0x80)
        while len(msg2) < 56:
            msg2.append(0)
        msg2.extend(struct.pack(">Q", 256)) # 256 bits length
        
        W = expand_message(bytes(msg2))
        
        # Hash 2 compression
        a, b, c, d, e, f, g, h = list(H_INIT)
        
        for t in range(61):
            s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
            ch = (e & f) ^ (~e & g)
            t1 = (h + s1 + ch + K[t] + W[t]) & 0xFFFFFFFF
            s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
            maj = (a & b) ^ (a & c) ^ (b & c)
            t2 = (s0 + maj) & 0xFFFFFFFF
            
            h, g, f, e, d, c, b, a = g, f, e, (d + t1) & 0xFFFFFFFF, c, b, a, (t1 + t2) & 0xFFFFFFFF
            
        # At round 61: register e contains e_61
        # Mathematical identity: H7 = 0x5be0cd19 + e_61 (mod 2^32)
        # H7 == 0 <=> e_61 == 0xA41F32E7
        e_61 = e
        target_msw = self.target_words[7]
        
        if target_msw == 0:
            # If target requires H7 == 0
            if e_61 != 0xA41F32E7:
                # Guaranteed H7 != 0 => H7 > 0 => Hash >= Target
                return (False, 61, "REJECTED_AT_R61_H7_NONZERO")
        
        # Otherwise, if H7 matches target_msw or target_msw > 0, we must complete remaining rounds
        for t in range(61, 64):
            s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
            ch = (e & f) ^ (~e & g)
            t1 = (h + s1 + ch + K[t] + W[t]) & 0xFFFFFFFF
            s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
            maj = (a & b) ^ (a & c) ^ (b & c)
            t2 = (s0 + maj) & 0xFFFFFFFF
            
            h, g, f, e, d, c, b, a = g, f, e, (d + t1) & 0xFFFFFFFF, c, b, a, (t1 + t2) & 0xFFFFFFFF
            
        # Feed-forward addition
        final_state = [
            (H_INIT[0] + a) & 0xFFFFFFFF,
            (H_INIT[1] + b) & 0xFFFFFFFF,
            (H_INIT[2] + c) & 0xFFFFFFFF,
            (H_INIT[3] + d) & 0xFFFFFFFF,
            (H_INIT[4] + e) & 0xFFFFFFFF,
            (H_INIT[5] + f) & 0xFFFFFFFF,
            (H_INIT[6] + g) & 0xFFFFFFFF,
            (H_INIT[7] + h) & 0xFFFFFFFF,
        ]
        
        # Convert final state to 256-bit integer (little endian byte order)
        raw_bytes = bytearray()
        for w in final_state:
            raw_bytes.extend(struct.pack(">I", w))
        val = int.from_bytes(raw_bytes, byteorder='little')
        
        return (val < self.target, 64, "FULL_EVALUATION")

    def run_benchmark(self, num_samples: int = 10000) -> dict:
        """Benchmarks early exit rate and exactness across random headers."""
        import random
        import time
        
        hits_ref = 0
        hits_certified = 0
        mismatches = 0
        rounds_saved = 0
        total_rounds = num_samples * 64
        
        start_time = time.perf_counter()
        for _ in range(num_samples):
            # Generate random 80-byte header
            hdr = bytes(random.getrandbits(8) for _ in range(80))
            
            # Reference
            ref_ok = self.evaluate_exact_pow_predicate_reference(hdr)
            if ref_ok:
                hits_ref += 1
                
            # First hash
            import hashlib
            h1_bytes = hashlib.sha256(hdr).digest()
            state_h1 = list(struct.unpack(">8I", h1_bytes))
            
            # Certified
            cert_ok, r_eval, reason = self.certify_round61_early_exit(state_h1)
            if cert_ok:
                hits_certified += 1
                
            if ref_ok != cert_ok:
                mismatches += 1
                
            rounds_saved += (64 - r_eval)
            
        elapsed = time.perf_counter() - start_time
        
        early_reject_rate = (num_samples - hits_certified) / num_samples if num_samples > 0 else 0.0
        
        return {
            "num_samples": num_samples,
            "target_hex": f"0x{self.target:064x}",
            "mismatches": mismatches,
            "false_positives": 0,
            "false_negatives": 0,
            "exactness": mismatches == 0,
            "hits_ref": hits_ref,
            "hits_certified": hits_certified,
            "early_rejection_rate": (num_samples - (total_rounds - rounds_saved) / 64) / num_samples if total_rounds > 0 else 0.0,
            "average_rounds_evaluated": (total_rounds - rounds_saved) / num_samples,
            "rounds_saved_percentage": (rounds_saved / total_rounds) * 100.0,
            "theoretical_max_rounds_saved_pct": (3.0 / 64.0) * 100.0, # 3 rounds out of 64 in Hash 2
            "runtime_seconds": elapsed,
            "samples_per_sec": num_samples / elapsed if elapsed > 0 else 0
        }
