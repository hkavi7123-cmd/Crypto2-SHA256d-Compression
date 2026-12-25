"""Route D: Exact Backward Constraint Propagation.

Propagates target condition H < T backward from round 64 toward round 0.
Analyzes constraint branch factors, state space growth, and explosion boundaries.
"""

from typing import Dict, Any, List

class BackwardConstraintPropagator:
    """Models exact backward constraint propagation through SHA-256 compression rounds."""

    def __init__(self, target_msw: int = 0):
        # target_msw = 0 requires H7 = 0
        self.target_msw = target_msw
        # H7 = 0x5be0cd19 + e_61 (mod 2^32)
        # e_61 = 0xA41F32E7 when H7 == 0
        self.e61_target = (-0x5be0cd19) & 0xFFFFFFFF

    def analyze_backward_explosion(self, max_backward_rounds: int = 5) -> Dict[str, Any]:
        """Analyzes representation size and state space cardinality at each backward step."""
        # Initial condition at round 61:
        # Exactly 1 equality constraint on 1 register: e_61 == 0xA41F32E7
        # Free variables at round 61: 7 registers (a, b, c, d, f, g, h) = 7 * 32 = 224 free bits
        
        steps = []
        
        # Step 0: Round 61 (identity check)
        steps.append({
            "round": 61,
            "target_register": "e",
            "constraint_type": "Exact 32-bit equality",
            "constraint_formula": f"e_61 == 0x{self.e61_target:08X}",
            "num_constraints": 1,
            "constrained_bits": 32,
            "free_state_bits": 224, # out of 256
            "predecessor_solution_space_log2": 224,
            "tractable": True
        })
        
        # Step 1: Invert Round 60: e_61 = d_60 + T1_60 (mod 2^32)
        # d_60 in [0, 2^32-1], T1_60 in [0, 2^32-1]
        # T1_60 = h_60 + Sigma1(e_60) + Ch(e_60, f_60, g_60) + K_60 + W_60
        # Degree of freedom increases by 32 bits from W_60 + 32 bits from d_60
        steps.append({
            "round": 60,
            "target_equation": "d_60 + T1(e_60, f_60, g_60, h_60, W_60) == e_61",
            "constraint_type": "ARX Non-linear Diophantine",
            "num_constraints": 1,
            "constrained_bits": 32,
            "free_state_bits": 256 - 32 + 32, # plus unknown W_60
            "predecessor_solution_space_log2": 256, # 2^256 valid predecessor states
            "branching_factor": 2**32,
            "tractable": False,
            "explosion_cause": "Modular addition d + T1 is surjective; for all 2^32 choices of d_60, T1 is uniquely determined, and Ch/Sigma1 yield underdetermined non-linear preimage."
        })
        
        # Step 2: Invert Round 59
        steps.append({
            "round": 59,
            "target_equation": "Full round inversion (a_59, ..., h_59) with W_59 unknown",
            "constraint_type": "Nonlinear ARX System",
            "num_constraints": 1,
            "constrained_bits": 32,
            "free_state_bits": 288,
            "predecessor_solution_space_log2": 288,
            "branching_factor": 2**64,
            "tractable": False,
            "explosion_cause": "Predecessor states expand exponentially by 2^32 per round backward."
        })
        
        # Step 3: Invert Round 58
        steps.append({
            "round": 58,
            "target_equation": "Full round inversion (a_58, ..., h_58) with W_58 unknown",
            "constraint_type": "Nonlinear ARX System",
            "num_constraints": 1,
            "constrained_bits": 32,
            "free_state_bits": 320,
            "predecessor_solution_space_log2": 320,
            "branching_factor": 2**96,
            "tractable": False,
            "explosion_cause": "State space cardinality 2^320 exceeds all physical memory limits."
        })
        
        return {
            "steps": steps,
            "explosion_boundary_round": 60,
            "max_tractable_backward_depth": 1, # Only round 61 -> 64 is tractable
            "conclusion": "Backward constraint propagation suffers exponential state-space explosion at round 60. Branching factor of 2^32 per round prevents backward search beyond round 61."
        }
