"""
Analyzes disassembly of 2-way reference, Candidate A, and Candidate B
to quantify stack frame size, stack spills/reloads, loads/stores per hash,
and loop instruction density.
"""

import re
import json

def analyze_file(path, name, hashes_per_iter):
    with open(path, "r") as f:
        text = f.read()

    # Find stack allocation
    m_sub = re.search(r"sub\s+rsp,\s*([0-9A-Fa-f]+)h?", text)
    stack_bytes = int(m_sub.group(1), 16) if m_sub else 0

    # Count stack spills (stores to [rsp...])
    spills = len(re.findall(r"(?:movaps|movups|movdqa|movdqu|vmovaps|vmovups|vmovdqa|vmovdqu)\s+.*\[rsp", text, re.IGNORECASE))

    # Count stack reloads (loads from [rsp...])
    reloads = len(re.findall(r"(?:movaps|movups|movdqa|movdqu|vmovaps|vmovups|vmovdqa|vmovdqu)\s+(?:xmm\d+|ymm\d+),\s*.*\[rsp", text, re.IGNORECASE))

    # Count all loads
    total_loads = len(re.findall(r"(?:mov|vmov|paddd|vpaddd|palignr|vpalignr|sha256msg|sha256rnds2).*,.*\[", text, re.IGNORECASE))

    # Count all stores
    total_stores = len(re.findall(r"(?:mov|vmov).*\],\s*(?:xmm|ymm|[re]?[a-d]x|[re]?[s|d]i|r\d+)", text, re.IGNORECASE))

    # Count total instructions
    total_instrs = len(re.findall(r"^\s+[0-9A-Fa-f]+:\s+[0-9A-Fa-f]{2}", text, re.MULTILINE))

    # Count branches
    branches = len(re.findall(r"\s+(?:j[a-z]+|call|ret)\s+", text, re.IGNORECASE))

    return {
        "kernel_name": name,
        "hashes_per_loop_iteration": hashes_per_iter,
        "stack_frame_bytes": stack_bytes,
        "stack_spill_instructions": spills,
        "stack_reload_instructions": reloads,
        "total_memory_loads": total_loads,
        "total_memory_stores": total_stores,
        "loads_per_hash": total_loads / hashes_per_iter if hashes_per_iter > 0 else 0,
        "stores_per_hash": total_stores / hashes_per_iter if hashes_per_iter > 0 else 0,
        "total_kernel_instructions": total_instrs,
        "loop_branches": branches
    }

res_2way = analyze_file("disasm_energy_opt.txt", "2-Way Reference (kernel_energy_opt)", 2)
res_4way_A = analyze_file("disasm_4way_A.txt", "Candidate A: Pure 4-Way (kernel_sha_4way_A)", 4)
res_4way_B = analyze_file("disasm_4way_B.txt", "Candidate B: Unrolled 4-Way Zero-Spill (kernel_sha_4way_B)", 4)

print("=" * 80)
print("REGISTER-PRESSURE & MEMORY TRAFFIC ANALYSIS (SECTION 7)")
print("=" * 80)
for r in [res_2way, res_4way_A, res_4way_B]:
    print(f"\n--- {r['kernel_name']} ---")
    print(f"  Hashes per Loop Iteration: {r['hashes_per_loop_iteration']}")
    print(f"  Stack Frame Allocated:     {r['stack_frame_bytes']} bytes")
    print(f"  Stack Spill Stores:        {r['stack_spill_instructions']}")
    print(f"  Stack Reload Loads:        {r['stack_reload_instructions']}")
    print(f"  Total Memory Loads:        {r['total_memory_loads']} ({r['loads_per_hash']:.1f} loads/hash)")
    print(f"  Total Memory Stores:       {r['total_memory_stores']} ({r['stores_per_hash']:.1f} stores/hash)")
    print(f"  Total Instructions:        {r['total_kernel_instructions']}")

with open(r"d:\crypto2\experiments\four_way_sha_attack\register_pressure_analysis.json", "w") as f:
    json.dump({"comparison": [res_2way, res_4way_A, res_4way_B]}, f, indent=2)

print("\nSaved to experiments/four_way_sha_attack/register_pressure_analysis.json")
