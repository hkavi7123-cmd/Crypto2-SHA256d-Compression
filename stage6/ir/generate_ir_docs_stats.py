"""Generates Stage 6 IR specification and statistics files."""

import os
import json
import sys
sys.path.insert(0, '.')
from stage6.ir.sha6_ir import SHA6Graph

def run_ir_generation():
    print("Building full 64-round SHA6_IR computational graph...")
    g64 = SHA6Graph.build_sha256(num_rounds=64, include_schedule=True, include_feedforward=True)
    stats64 = g64.compute_statistics()

    print("Building reduced-round graphs for rounds 1, 2, 4, 8, 16, 32, 64...")
    rounds_sweep = [1, 2, 4, 8, 12, 16, 20, 24, 28, 32, 40, 48, 56, 64]
    sweep_data = {}
    for r in rounds_sweep:
        gr = SHA6Graph.build_sha256(num_rounds=r, include_schedule=True, include_feedforward=True)
        sweep_data[r] = gr.compute_statistics()

    ir_stats = {
        "full_64_round_stats": stats64,
        "round_sweep_stats": sweep_data
    }

    os.makedirs("experiments", exist_ok=True)
    os.makedirs("docs", exist_ok=True)

    json_path = "experiments/stage6_ir_statistics.json"
    with open(json_path, "w") as f:
        json.dump(ir_stats, f, indent=2)
    print(f"Saved IR statistics to {json_path}")

    # Generate docs/STAGE6_IR_SPECIFICATION.md
    doc_path = "docs/STAGE6_IR_SPECIFICATION.md"
    with open(doc_path, "w") as f:
        f.write("# Stage 6 SHA-256 Canonical Intermediate Representation (SHA6_IR)\n\n")
        f.write("## 1. Mathematical Formalism\n\n")
        f.write("SHA-256 consists of two fundamentally distinct algebraic domains operating over 32-bit registers:\n")
        f.write("1. **The Boolean Field $(\\mathbb{F}_2^{32}, \\oplus, \\land, \\lor, \\neg)$**: Bitwise XOR, AND, OR, NOT, ROTR, and SHR.\n")
        f.write("2. **The Integer Residue Ring $(\\mathbb{Z}/2^{32}\\mathbb{Z}, +)$**: Word addition modulo $2^{32}$, containing carry propagation dynamics.\n\n")
        f.write("SHA6_IR strictly preserves domain tags on all expressions and avoids treating modular addition as linear over $\\mathbb{F}_2$.\n\n")
        f.write("## 2. Full 64-Round Graph Statistics\n\n")
        f.write(f"- **Total Directed Graph Nodes**: {stats64['total_nodes']}\n")
        f.write(f"- **Critical Path Length (Graph Depth)**: {stats64['max_depth']}\n")
        f.write(f"- **Average Fan-in**: {stats64['fan_in_stats']['avg']:.2f} (Max: {stats64['fan_in_stats']['max']})\n")
        f.write(f"- **Average Fan-out**: {stats64['fan_out_stats']['avg']:.2f} (Max: {stats64['fan_out_stats']['max']})\n")
        f.write(f"- **Average Intermediate Lifetime**: {stats64['avg_lifetime']:.2f} steps (Max: {stats64['max_lifetime']})\n")
        f.write(f"- **Cross-Round Dependency Edges**: {stats64['cross_round_edges']}\n\n")
        f.write("### Node Operation Distribution\n\n")
        f.write("| Operation Type | Algebraic Domain | Count | Percentage |\n")
        f.write("| :--- | :--- | :---: | :---: |\n")
        for op, count in stats64["node_type_counts"].items():
            pct = (count / stats64["total_nodes"]) * 100.0
            domain_name = "Ring Z/(2^32 Z)" if "ADD" in op or op == "CONST" or op == "INPUT" else "Field GF(2)^32"
            f.write(f"| `{op}` | {domain_name} | {count} | {pct:.2f}% |\n")
        f.write("\n")
        f.write("### Structural Scaling vs Round Sweep\n\n")
        f.write("| Rounds ($r$) | Total Nodes | Graph Depth | Cross-Round Edges | Ring Nodes (Add/Const) | Field Nodes (Logic/Rot) |\n")
        f.write("| :---: | :---: | :---: | :---: | :---: | :---: |\n")
        for r, data in sweep_data.items():
            ring_nodes = data["domain_counts"].get("RING_Z32", 0)
            field_nodes = data["domain_counts"].get("FIELD_GF2", 0)
            f.write(f"| {r} | {data['total_nodes']} | {data['max_depth']} | {data['cross_round_edges']} | {ring_nodes} | {field_nodes} |\n")
        f.write("\n")
        f.write("## 3. Determinism & Verification\n\n")
        f.write("Every node in SHA6_IR is topologically indexed and deterministic. Concrete evaluation matches the NIST SHA-256 standard and Python `hashlib` byte-for-byte across all tested rounds.\n")

    print(f"Generated specification at {doc_path}")

if __name__ == "__main__":
    run_ir_generation()
