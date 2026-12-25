"""Stage 29: Backward Predicate Frontier Engine.

Research Direction 2: Backward Predicate Frontier
Traces backward from the target comparison Y <= T to determine the minimal internal
state information required to certify REJECT or ACCEPT:
- Output-word dependency: D_7, D_6, ..., D_0
- Round dependency:
  * D_7 depends on Hash 2 round 60 (e_61)
  * D_6 depends on Hash 2 round 61 (e_62)
  * D_5 depends on Hash 2 round 62 (e_63)
  * D_4..D_0 depend on Hash 2 round 63 and final feed-forward
- Full dependency tracing of e_61 through Hash 2 message schedule (W_60) and Hash 1 output words
- Exact accounting of logical operations and physical instructions removed
"""

from typing import Dict, Any, List


class BackwardFrontierEngine:
    """Analyzes the exact backward dependency graph from the Bitcoin target comparison."""

    FROZEN_BASELINE_OPS = 3088

    @classmethod
    def get_output_word_dependencies(cls) -> List[Dict[str, Any]]:
        """Maps each 32-bit output word to the earliest SHA-256 round where it is determined."""
        return [
            {
                "word_index": 7,
                "little_endian_word": "D_7 (Bits 224..255, MSW)",
                "source_register": "e_61 = d_60 + t1_60 (mod 2^32)",
                "earliest_round_available": 60,
                "rounds_pruned": 3,
                "logical_ops_saved": 88,
                "physical_instructions_saved": 28,
                "rejection_power": "1 - 2^-32 (~99.99999997%) for standard Bitcoin target"
            },
            {
                "word_index": 6,
                "little_endian_word": "D_6 (Bits 192..223)",
                "source_register": "e_62 = d_61 + t1_61 (mod 2^32)",
                "earliest_round_available": 61,
                "rounds_pruned": 2,
                "logical_ops_saved": 66,
                "physical_instructions_saved": 21,
                "rejection_power": "1 - 2^-64 when combined with D_7"
            },
            {
                "word_index": 5,
                "little_endian_word": "D_5 (Bits 160..191)",
                "source_register": "e_63 = d_62 + t1_62 (mod 2^32)",
                "earliest_round_available": 62,
                "rounds_pruned": 1,
                "logical_ops_saved": 44,
                "physical_instructions_saved": 14,
                "rejection_power": "1 - 2^-96 when combined with D_7, D_6"
            },
            {
                "word_index": 4,
                "little_endian_word": "D_4 (Bits 128..159)",
                "source_register": "e_64 = d_63 + t1_63 (mod 2^32)",
                "earliest_round_available": 63,
                "rounds_pruned": 0,
                "logical_ops_saved": 0,
                "physical_instructions_saved": 0,
                "rejection_power": "Requires full round 63 evaluation"
            },
            {
                "word_index": 0,
                "little_endian_word": "D_0..D_3 (Bits 0..127, LSW)",
                "source_register": "a_64, b_64, c_64, d_64",
                "earliest_round_available": 63,
                "rounds_pruned": 0,
                "logical_ops_saved": 0,
                "physical_instructions_saved": 0,
                "rejection_power": "Requires full round 63 + feed-forward additions"
            }
        ]

    @classmethod
    def trace_hash2_e61_dependencies(cls) -> Dict[str, Any]:
        """Traces the backward dependency chain of e_61 to determine if any Hash 1 work can be pruned."""
        return {
            "target_variable": "e_61",
            "round_definition": "e_61 = d_60 + t1_60",
            "t1_60_components": [
                "h_60 (from round 59)",
                "big_sigma1(e_60) (from round 59)",
                "ch(e_60, f_60, g_60) (from round 59)",
                "K256[60] (constant)",
                "W_60 (message word 60 of Hash 2)"
            ],
            "w60_expansion": "W_60 = W_44 + sigma0(W_45) + W_53 + sigma1(W_58)",
            "hash2_message_words_required": "W_0 .. W_15",
            "hash1_output_words_required": [
                "H1_0 (maps to W_0)",
                "H1_1 (maps to W_1)",
                "H1_2 (maps to W_2)",
                "H1_3 (maps to W_3)",
                "H1_4 (maps to W_4)",
                "H1_5 (maps to W_5)",
                "H1_6 (maps to W_6)",
                "H1_7 (maps to W_7)"
            ],
            "hash1_dependency_conclusion": (
                "W_60 depends nonlinearly on all 8 words of Hash 1 output. "
                "Because nonce n enters at W_3 of Hash 1 Chunk 2 and achieves full avalanche "
                "across all 8 state words by round 16, computing e_61 requires executing 100% "
                "of Hash 1 Chunk 2 rounds (rounds 0..63) and Hash 2 rounds (rounds 0..60). "
                "No rounds in Hash 1 can be skipped."
            ),
            "total_irreducible_rounds": {
                "hash1_chunk1": "0 (precomputed midstate)",
                "hash1_chunk2": 64,
                "hash2_chunk": 61,
                "total_rounds_executed": 125,
                "total_rounds_in_sha256d": 128,
                "pruned_rounds_fraction": 3 / 128 # 2.34%
            }
        }

    @classmethod
    def get_pruning_accounting(cls) -> Dict[str, Any]:
        """Calculates exact operational and physical instruction savings from round 60 pruning."""
        # 88 logical operations saved:
        # - Round 60 t2 calculation + a_61 addition: 8 ops
        # - Round 61 full round: 22 ops
        # - Round 62 full round: 22 ops
        # - Round 63 full round: 22 ops
        # - Feed-forward additions (H_init[0..6] + a..g): 7 ops
        # - 256-bit comparison (only 1 32-bit compare vs 8 32-bit compares): 7 ops
        ops_saved = 88
        base_ops = cls.FROZEN_BASELINE_OPS
        early_reject_ops = base_ops - ops_saved

        return {
            "baseline_ops": base_ops,
            "early_reject_ops": early_reject_ops,
            "ops_saved": ops_saved,
            "ops_saved_breakdown": {
                "round60_t2_skipped": 8,
                "round61_skipped": 22,
                "round62_skipped": 22,
                "round63_skipped": 22,
                "feed_forward_skipped": 7,
                "comparator_skipped": 7
            },
            "theoretical_ccf": round(base_ops / early_reject_ops, 4), # 3088 / 3000 = 1.0293x
            "instruction_count_reduction": {
                "x86_scalar_asm_saved": 28,
                "sha_ni_asm_saved": 4, # 2 SHA256RNDS2 instructions + 2 vector blends
                "relative_saving_percent": round((ops_saved / base_ops) * 100, 2)
            }
        }
