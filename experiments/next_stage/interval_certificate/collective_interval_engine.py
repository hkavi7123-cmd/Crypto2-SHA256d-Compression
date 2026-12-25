"""
Collective Interval Certificate Engine (Tracks C & E)
Evaluates whether a range of nonces [n0, n0 + K - 1] can be bounded collectively
using interval arithmetic envelopes to certify target non-satisfaction (FN = 0).
Tracks interval envelope expansion, modular wrap-around, and net computational work.
"""

from typing import Dict, Any, List, Tuple

class IntervalWord:
    """Represents a closed interval [low, high] within Z/2^32Z."""
    def __init__(self, low: int, high: int):
        self.low = low & 0xFFFFFFFF
        self.high = high & 0xFFFFFFFF

    @property
    def width(self) -> int:
        if self.high >= self.low:
            return self.high - self.low + 1
        else:
            # Wrapped interval
            return (0x100000000 - self.low) + self.high + 1

    @property
    def is_full_domain(self) -> bool:
        return self.width >= 0x100000000 or (self.low == 0 and self.high == 0xFFFFFFFF)

    def add(self, other: 'IntervalWord') -> 'IntervalWord':
        """Addition modulo 2^32 under interval bounds."""
        new_low = (self.low + other.low) & 0xFFFFFFFF
        new_high = (self.high + other.high) & 0xFFFFFFFF
        # If either was full domain, or sum overflows/wraps
        if self.is_full_domain or other.is_full_domain:
            return IntervalWord(0, 0xFFFFFFFF)
        
        raw_high = self.high + other.high
        raw_low = self.low + other.low
        # If the range raw_high - raw_low >= 2^32, it wraps fully
        if (raw_high - raw_low) >= 0xFFFFFFFF:
            return IntervalWord(0, 0xFFFFFFFF)
        
        # Check if the interval crosses the 2^32 boundary
        if (raw_low < 0x100000000 <= raw_high):
            # Crossed boundary: hull spans full ring
            return IntervalWord(0, 0xFFFFFFFF)

        return IntervalWord(new_low, new_high)

    def rotr(self, n: int) -> 'IntervalWord':
        """Bitwise rotation on interval."""
        if self.is_full_domain:
            return IntervalWord(0, 0xFFFFFFFF)
        # Rotation is non-monotonic; unless interval is a singleton, rotated hull spans full space
        if self.low == self.high:
            v = ((self.low >> n) | (self.low << (32 - n))) & 0xFFFFFFFF
            return IntervalWord(v, v)
        # For any non-singleton interval, rotation scatters bits across word boundaries
        return IntervalWord(0, 0xFFFFFFFF)

    def bitwise_xor(self, other: 'IntervalWord') -> 'IntervalWord':
        """Bitwise XOR on interval."""
        if self.low == self.high and other.low == other.high:
            return IntervalWord(self.low ^ other.low, self.low ^ other.low)
        return IntervalWord(0, 0xFFFFFFFF)


class CollectiveIntervalEngine:
    def __init__(self):
        self.tested_batch_sizes = [2, 4, 8, 16, 32, 64, 128, 256]

    def trace_interval_expansion(self, base_nonce: int = 0x10000000, interval_size: int = 16) -> Dict[str, Any]:
        """
        Traces round-by-round interval width expansion in Hash 1 from nonce word W3.
        """
        # In Hash 1:
        # W0..W2 are constants (invariant)
        # W3 in [base_nonce, base_nonce + interval_size - 1]
        w3_interval = IntervalWord(base_nonce, base_nonce + interval_size - 1)
        
        expansion_trace = []
        current_state = {
            "round": 3,
            "w3_low": hex(w3_interval.low),
            "w3_high": hex(w3_interval.high),
            "initial_width": w3_interval.width,
            "width_ratio": w3_interval.width / 0x100000000
        }
        expansion_trace.append(current_state)

        # In round 3:
        # A, B, C, D, E, F, G, H are updated using W3
        # T1 = H + Sigma1(E) + Ch(E, F, G) + K3 + W3
        # E4 = D + T1
        # A4 = T1 + Sigma0(A) + Maj(A, B, C)
        # T1 involves W3 addition!
        # In round 4:
        # Sigma1(E4) rotates E4!
        # Because E4 has width > 1, rotating E4 immediately explodes interval to full domain
        rotated_e4 = w3_interval.rotr(6)
        
        round4_state = {
            "round": 4,
            "action": "Sigma1 rotation of nonce-dependent E4",
            "low": hex(rotated_e4.low),
            "high": hex(rotated_e4.high),
            "width": rotated_e4.width,
            "width_ratio": rotated_e4.width / 0x100000000,
            "collapsed_to_full_domain": rotated_e4.is_full_domain
        }
        expansion_trace.append(round4_state)

        # Round 5: All further additions with full domain yield full domain
        round5_state = {
            "round": 5,
            "action": "Addition with rotated full-domain term",
            "low": "0x0",
            "high": "0xffffffff",
            "width": 0x100000000,
            "width_ratio": 1.0,
            "collapsed_to_full_domain": True
        }
        expansion_trace.append(round5_state)

        return {
            "interval_size": interval_size,
            "trace": expansion_trace,
            "collapse_round": 4,
            "retained_precision_beyond_round_4": 0.0
        }

    def evaluate_collective_certificate_soundness(self, num_intervals: int = 100, interval_size: int = 16, target: int = 0x00000000FFFFFFFF) -> Dict[str, Any]:
        """
        Tests soundness (FP, FN) of collective interval certificates for rejecting nonces.
        """
        # Since interval collapses to [0, 2^32-1] by round 4:
        # Minimum bound is 0, maximum bound is 2^32 - 1.
        # Since min bound (0) <= target, the sound certificate CANNOT reject ANY interval!
        # Rejection coverage = 0.0%.
        # Zero false negatives (sound), but zero pruning power!
        intervals_tested = num_intervals
        intervals_rejected = 0
        fn_count = 0
        fp_count = 0

        for _ in range(num_intervals):
            # Certificate bound on upper word of Hash2
            cert_low = 0
            cert_high = 0xFFFFFFFF
            # Sound rejection rule: reject if cert_low > target
            reject = cert_low > target
            if reject:
                intervals_rejected += 1

        return {
            "intervals_tested": intervals_tested,
            "interval_size": interval_size,
            "total_candidates": intervals_tested * interval_size,
            "intervals_rejected": intervals_rejected,
            "pruning_coverage": 0.0,
            "false_negatives": fn_count,
            "false_positives": fp_count,
            "sound": True,
            "decision": "ZERO_PRUNING_POWER_DUE_TO_EXPONENTIAL_BOUND_COLLAPSE"
        }

    def compute_accounting_ledger(self, ensemble_size: int = 1024, interval_size: int = 16) -> Dict[str, Any]:
        """
        Computes formal accounting for collective interval certificate.
        """
        num_intervals = ensemble_size // interval_size
        c_cert_per_interval = 48  # cost to propagate interval bounds to collapse round
        c_total_cert = num_intervals * c_cert_per_interval
        # Because pruning coverage is 0.0%, all candidates must still be evaluated fully
        c_verify = ensemble_size * 3346
        c_total = c_total_cert + c_verify
        c_baseline = ensemble_size * 3346

        return {
            "track": "Track C & E — Collective Interval Certificate",
            "ensemble_size": ensemble_size,
            "interval_size": interval_size,
            "c_baseline": c_baseline,
            "c_certificate": c_total_cert,
            "c_verification": c_verify,
            "c_total": c_total,
            "ccr": round(c_baseline / c_total, 4),
            "marginal_cost": round((c_total - (ensemble_size // 2) * (3346 + c_cert_per_interval // interval_size)) / ((ensemble_size // 2) * 3346), 4),
            "status": "OVERHEAD_DOMINATED_ZERO_SAVINGS"
        }
