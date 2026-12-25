"""
Experiment A: Exact Dependency Graph Engine for SHA-256 Message Schedule
Constructs the complete dependency Directed Acyclic Graph (DAG) for:
    W_0 ... W_15 -> W_16 -> ... -> W_63
specifically in the context of Bitcoin Block 1 (where only W_3 is the variable nonce n).

Annotates every node t in [0..63] with:
  - Variable dependencies (words influenced by W_3)
  - Constant dependencies (fixed header words W_0..W_2, W_4..W_15)
  - Bitwise rotation (ROTR) operations
  - Bitwise XOR operations
  - Shift-right (SHR) operations
  - Modular addition (+ mod 2^32) operations
  - Carry dependency chains
"""

import json
import os
from typing import Dict, Any, List, Set

class DependencyGraphEngine:
    """
    Constructs and analyzes the exact DAG of SHA-256 message schedule expansion.
    """
    CANONICAL_BASELINE_OPS = 3346

    def __init__(self):
        pass

    def build_dependency_dag(self) -> Dict[str, Any]:
        """
        Builds the 64-node dependency DAG for SHA-256 Block 1.
        In Block 1 of Bitcoin block header:
          - W_0, W_1, W_2: Header constants (timestamp, bits)
          - W_3: Variable nonce n
          - W_4 = 0x80000000 (padding)
          - W_5 .. W_14 = 0 (padding)
          - W_15 = 640 (length)
        """
        nodes = {}
        variable_words = {3} # Initially only W_3 is variable

        for t in range(64):
            if t < 16:
                is_var = (t == 3)
                nodes[t] = {
                    "word_index": t,
                    "is_input_word": True,
                    "is_variable": is_var,
                    "is_constant": not is_var,
                    "constant_value_desc": f"Header word W_{t}" if t < 3 else ("Nonce W_3" if t == 3 else ("Padding 0x80000000" if t == 4 else ("Length 640" if t == 15 else "Padding 0x0"))),
                    "parents": [],
                    "rotr_ops": 0,
                    "xor_ops": 0,
                    "shr_ops": 0,
                    "add_ops": 0,
                    "total_ops": 0,
                    "depends_on_w3": is_var,
                    "derivation_path": "INPUT"
                }
            else:
                # W_t = sigma1(W_{t-2}) + W_{t-7} + sigma0(W_{t-15}) + W_{t-16} mod 2^32
                p_t_minus_2 = t - 2
                p_t_minus_7 = t - 7
                p_t_minus_15 = t - 15
                p_t_minus_16 = t - 16

                parents = [p_t_minus_2, p_t_minus_7, p_t_minus_15, p_t_minus_16]
                
                # Check which parents depend on W_3
                var_parents = [p for p in parents if p in variable_words]
                depends_on_w3 = len(var_parents) > 0
                if depends_on_w3:
                    variable_words.add(t)

                # Operations breakdown for W_t:
                # sigma0(x) = ROTR7(x) ^ ROTR18(x) ^ SHR3(x)  -> 2 ROTR, 1 SHR, 2 XOR = 5 ops
                # sigma1(x) = ROTR17(x) ^ ROTR19(x) ^ SHR10(x) -> 2 ROTR, 1 SHR, 2 XOR = 5 ops
                # 3 modular additions: (+ + +) = 3 ops
                # Total logical operations = 13 ops per word
                nodes[t] = {
                    "word_index": t,
                    "is_input_word": False,
                    "is_variable": depends_on_w3,
                    "is_constant": not depends_on_w3,
                    "parents": parents,
                    "parent_t_minus_2": p_t_minus_2,
                    "parent_t_minus_7": p_t_minus_7,
                    "parent_t_minus_15": p_t_minus_15,
                    "parent_t_minus_16": p_t_minus_16,
                    "variable_parents": var_parents,
                    "constant_parents": [p for p in parents if p not in variable_words],
                    "rotr_ops": 4, # 2 from sigma1, 2 from sigma0
                    "xor_ops": 4,  # 2 from sigma1, 2 from sigma0
                    "shr_ops": 2,  # 1 from sigma1, 1 from sigma0
                    "add_ops": 3,  # 3 modular additions
                    "total_ops": 13,
                    "depends_on_w3": depends_on_w3,
                    "derivation_path": f"sigma1(W_{p_t_minus_2}) + W_{p_t_minus_7} + sigma0(W_{p_t_minus_15}) + W_{p_t_minus_16}"
                }

        # Analyze summary metrics
        total_constant_words = sum(1 for n in nodes.values() if n["is_constant"])
        total_variable_words = sum(1 for n in nodes.values() if n["is_variable"])
        schedule_ops_total = sum(n["total_ops"] for t, n in nodes.items() if t >= 16)
        
        # W_16 and W_17 are completely constant!
        constant_expanded_words = [t for t in range(16, 64) if nodes[t]["is_constant"]]
        variable_expanded_words = [t for t in range(16, 64) if nodes[t]["is_variable"]]

        return {
            "total_words": 64,
            "input_words_count": 16,
            "expanded_words_count": 48,
            "total_constant_words": total_constant_words,
            "total_variable_words": total_variable_words,
            "constant_expanded_words": constant_expanded_words, # [16, 17]
            "variable_expanded_words_count": len(variable_expanded_words), # 46 words (18..63)
            "total_schedule_ops": schedule_ops_total, # 48 * 13 = 624 ops
            "constant_precomputable_schedule_ops": len(constant_expanded_words) * 13, # 26 ops
            "nonce_dependent_schedule_ops": len(variable_expanded_words) * 13, # 598 ops
            "nodes": nodes
        }

    def generate_dependency_report_markdown(self, dag_data: Dict[str, Any]) -> str:
        """
        Generates markdown documentation for MESSAGE_SCHEDULE_DEPENDENCY_REPORT.md.
        """
        lines = [
            "# SHA-256 MESSAGE SCHEDULE DEPENDENCY GRAPH REPORT",
            "",
            "**Workload:** Bitcoin Block 1 Message Expansion ($W_{16} \\dots W_{63}$)  ",
            "**Variable Nonce Location:** Word $W_3$ ($n \\in \\{0,1\\}^{32}$)  ",
            "",
            "---",
            "",
            "## 1. Executive Summary",
            "",
            f"- **Total Words:** 64 ($W_0 \\dots W_{63}$)",
            f"- **Input Words:** 16 ($W_0 \\dots W_{15}$)",
            f"- **Expanded Words:** 48 ($W_{16} \\dots W_{63}$)",
            f"- **Total Variable Words Influenced by $W_3$:** {dag_data['total_variable_words']} words",
            f"- **Fully Constant Expanded Words:** {dag_data['constant_expanded_words']} (Words 16 and 17)",
            f"- **Variable Expanded Words:** 46 words ($W_{18} \\dots W_{63}$)",
            f"- **Schedule Operations Total:** {dag_data['total_schedule_ops']} ops (48 words $\\times$ 13 ops/word)",
            f"- **Precomputable Constant Schedule Operations:** {dag_data['constant_precomputable_schedule_ops']} ops",
            f"- **Nonce-Dependent Schedule Operations:** {dag_data['nonce_dependent_schedule_ops']} ops",
            "",
            "---",
            "",
            "## 2. Structural Injection & Propagation Pathways",
            "",
            "In Bitcoin Proof-of-Work, Block 1 message words $W_0, W_1, W_2$ are constant header fields, $W_4..W_{14}$ are deterministic padding, and $W_{15}$ is the length constant (640).",
            "The nonce is injected exclusively at word $W_3$.",
            "",
            "### Early Recurrence Behavior:",
            "1. **$W_{16}$:** $\\sigma_1(W_{14}) + W_9 + \\sigma_0(W_1) + W_0$.",
            "   - **Dependency:** $t-2=14, t-7=9, t-15=1, t-16=0$.",
            "   - **Status:** **100% CONSTANT**. Zero dependence on $W_3$.",
            "2. **$W_{17}$:** $\\sigma_1(W_{15}) + W_{10} + \\sigma_0(W_2) + W_1$.",
            "   - **Dependency:** $t-2=15, t-7=10, t-15=2, t-16=1$.",
            "   - **Status:** **100% CONSTANT**. Zero dependence on $W_3$.",
            "3. **$W_{18}$:** $\\sigma_1(W_{16}) + W_{11} + \\sigma_0(W_3) + W_2$.",
            "   - **Dependency:** Enters via $\\sigma_0(W_3)$ ($t-15=3$).",
            "   - **Status:** **Non-linear dependence**: $W_{18} = \\text{const} + \\sigma_0(W_3) \\pmod{2^{32}}$.",
            "4. **$W_{19}$:** $\\sigma_1(W_{17}) + W_{12} + \\sigma_0(W_4) + W_3$.",
            "   - **Dependency:** Enters directly via $W_3$ ($t-16=3$).",
            "   - **Status:** **Pure Linear Shift**: $W_{19} = \\text{const} + W_3 \\pmod{2^{32}}$.",
            "5. **$W_{20}$:** $\\sigma_1(W_{18}) + W_{13} + \\sigma_0(W_5) + W_4$.",
            "   - **Dependency:** Enters via $\\sigma_1(W_{18}) = \\sigma_1(\\text{const} + \\sigma_0(W_3))$.",
            "6. **$W_{21}$:** $\\sigma_1(W_{19}) + W_{14} + \\sigma_0(W_6) + W_5$.",
            "   - **Dependency:** Enters via $\\sigma_1(W_{19}) = \\sigma_1(\\text{const} + W_3)$.",
            "",
            "---",
            "",
            "## 3. Propagation Graph Table ($W_{16} \\dots W_{63}$)",
            "",
            "| Word $W_t$ | Parents $(t-2, t-7, t-15, t-16)$ | Variable Parents | Is Variable? | Derivation Formula |",
            "|---|---|---|---|---|"
        ]

        for t in range(16, 64):
            n = dag_data["nodes"][str(t) if str(t) in dag_data["nodes"] else t]
            var_p_str = ", ".join(f"W_{p}" for p in n["variable_parents"]) if n["variable_parents"] else "None (Constant)"
            lines.append(f"| $W_{{{t}}}$ | $W_{{{n['parent_t_minus_2']}}}, W_{{{n['parent_t_minus_7']}}}, W_{{{n['parent_t_minus_15']}}}, W_{{{n['parent_t_minus_16']}}}$ | {var_p_str} | **{'YES' if n['is_variable'] else 'NO'}** | `{n['derivation_path']}` |")

        lines.extend([
            "",
            "---",
            "",
            "## 4. Architectural Implication",
            "",
            "- The precomputation of $W_{16}$ and $W_{17}$ saves exactly 26 logical operations per candidate.",
            "- From $W_{18}$ through $W_{63}$, all 46 words depend on $W_3$.",
            "- Because $\\sigma_0$ and $\\sigma_1$ contain bitwise rotations and right shifts, while the recurrence combines them through modular addition $\\pmod{2^{32}}$, the message schedule rapidly diffuses the 32 nonce bits across all subsequent words."
        ])

        return "\n".join(lines)
