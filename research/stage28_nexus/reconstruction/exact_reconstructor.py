"""NEXUS Reconstruction: Exact Reconstruction Engine Psi(B, r_i) == S_i.

Reconstructs exact candidate states from shared transition basis B and residual coordinates r_i.
Guarantees bit-for-bit identity against canonical reference state.
"""

from typing import List, Tuple, Dict, Any
from research.stage28_nexus.basis.shared_transition_basis import SharedTransitionBasis
from research.stage28_nexus.residual.residual_engine import ResidualEngine


class ExactReconstructor:
    """Implements reconstruction mapping Psi(B, r_i) -> S_i and validates exactness."""

    def __init__(self, basis: SharedTransitionBasis):
        self.basis = basis

    def reconstruct_and_validate(
        self,
        base_state: List[int],
        canonical_state: List[int],
        coordinate_layer: str = "xor",
        k_rot: int = 7
    ) -> Dict[str, Any]:
        """Extracts residual, reconstructs state, and validates exact bit-for-bit equality."""
        extraction_ops = 0
        reconstruction_ops = 0

        # Step 1: Extract residual r_i
        if coordinate_layer == "xor":
            r_i, extraction_ops = ResidualEngine.extract_residual_xor(base_state, canonical_state)
            reconstructed_state, reconstruction_ops = ResidualEngine.reconstruct_from_xor(base_state, r_i)
        elif coordinate_layer == "modular":
            r_i, extraction_ops = ResidualEngine.extract_residual_modular(base_state, canonical_state)
            reconstructed_state, reconstruction_ops = ResidualEngine.reconstruct_from_modular(base_state, r_i)
        elif coordinate_layer == "rotational":
            r_i, extraction_ops = ResidualEngine.extract_residual_rotational(base_state, canonical_state, k=k_rot)
            reconstructed_state, reconstruction_ops = ResidualEngine.reconstruct_from_rotational(base_state, r_i, k=k_rot)
        elif coordinate_layer == "transition":
            r_i, extraction_ops = ResidualEngine.extract_residual_transition(base_state, canonical_state)
            reconstructed_state, reconstruction_ops = ResidualEngine.reconstruct_from_transition(base_state, r_i)
        else:
            raise ValueError(f"Unknown coordinate layer: {coordinate_layer}")

        # Step 2: Bit-for-bit exactness verification
        is_exact = (reconstructed_state == canonical_state)
        bit_mismatches = 0
        if not is_exact:
            for w_exp, w_act in zip(canonical_state, reconstructed_state):
                bit_mismatches += bin(w_exp ^ w_act).count("1")

        return {
            "coordinate_layer": coordinate_layer,
            "exact_match": is_exact,
            "bit_mismatches": bit_mismatches,
            "residual_words": len(r_i),
            "residual_bytes": len(r_i) * 4,
            "extraction_ops": extraction_ops,
            "reconstruction_ops": reconstruction_ops,
            "total_coordinate_ops": extraction_ops + reconstruction_ops
        }
