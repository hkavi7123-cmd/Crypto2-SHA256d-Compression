"""Stage 26 Assembly Analyzer.

Inspects generated and manual x64 assembly for all kernel variants:
- Variant A (Stage 25 Baseline 2-Way)
- Variant B (Pipelined MASM 2-Way)
- Variant C (Compiler Intrinsics 2-Way)
- Variant E (Alternative 2-Way)
- 1-Way (Single Lane)
- 3-Way (3-Lane C Intrinsic)
- 4-Way (4-Lane Interleaved)

Counts:
- register spills (references to [rsp])
- loads and stores
- SHA instructions (sha256rnds2, sha256msg1, sha256msg2)
- shuffle instructions (pshufd, shufps, pshufb, palignr)
- integer/ALU instructions (add, sub, lea, bswap, pinsrd)
- stack pushes and pops in loop
- calls in loop
- total hot loop instructions
"""

import os
import re
import json

def analyze_asm_file(filepath: str, kernel_name: str) -> dict:
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    # Identify hot loop
    loop_start = -1
    loop_end = -1
    for i, line in enumerate(lines):
        # Match common loop start patterns
        if re.search(r'(loop_start|\$LL\d+@|vb_loop_start|ve_loop_start|v1_loop_start|eo_loop_start):', line, re.I):
            loop_start = i
            break
            
    if loop_start != -1:
        for i in range(loop_start + 1, len(lines)):
            if re.search(r'(loop_done|loop_next|\$LN\d+@|vb_loop_done|ve_loop_done|v1_loop_done|eo_loop_done):', lines[i], re.I):
                loop_end = i
                break
                
    if loop_start != -1 and loop_end != -1:
        hot_loop = lines[loop_start:loop_end]
    else:
        # Fallback to entire function
        hot_loop = lines

    spill_count = 0
    loads = 0
    stores = 0
    sha_rnds = 0
    sha_msg1 = 0
    sha_msg2 = 0
    shuffles = 0
    integer_ops = 0
    pushes = 0
    pops = 0
    calls = 0
    total_instructions = 0

    for l in hot_loop:
        line_clean = l.split(";")[0].strip()
        if not line_clean or line_clean.endswith(":"):
            continue
        total_instructions += 1

        # Spills: memory refs to rsp or rbp
        if re.search(r'\[rsp[\s\+\-]|\[rbp[\s\+\-]', line_clean, re.I):
            spill_count += 1

        # Pushes, pops, calls
        if re.search(r'\bpush\b', line_clean, re.I): pushes += 1
        if re.search(r'\bpop\b', line_clean, re.I): pops += 1
        if re.search(r'\bcall\b', line_clean, re.I): calls += 1

        # SHA instructions
        if re.search(r'\bsha256rnds2\b', line_clean, re.I): sha_rnds += 1
        elif re.search(r'\bsha256msg1\b', line_clean, re.I): sha_msg1 += 1
        elif re.search(r'\bsha256msg2\b', line_clean, re.I): sha_msg2 += 1

        # Shuffles
        if re.search(r'\b(pshufd|vpshufd|shufps|pshufb|vpshufb|palignr|vpalignr)\b', line_clean, re.I):
            shuffles += 1

        # Integer / ALU
        if re.search(r'\b(add|paddd|vpaddd|sub|lea|bswap|pinsrd|vpinsrd|xor|pxor|vpxor)\b', line_clean, re.I):
            integer_ops += 1

        # Loads and stores
        if re.search(r'\b(mov|movdqa|vmovdqa|movdqu|vmovdqu|vmovaps|movaps)\b', line_clean, re.I):
            if re.search(r'\[.+\]\s*,', line_clean): # store: [mem], reg
                stores += 1
            elif re.search(r',\s*\[.+\]', line_clean): # load: reg, [mem]
                loads += 1

    stride = 2
    if re.search(r'1[-_]?way', kernel_name, re.I): stride = 1
    elif re.search(r'3[-_]?way', kernel_name, re.I): stride = 3
    elif re.search(r'4[-_]?way', kernel_name, re.I): stride = 4

    return {
        "kernel": kernel_name,
        "stride_nonces": stride,
        "hot_loop_lines": len(hot_loop),
        "total_instructions": total_instructions,
        "instructions_per_hash": round(total_instructions / stride, 1),
        "register_spills_in_loop": spill_count,
        "spills_per_hash": round(spill_count / stride, 2),
        "memory_loads": loads,
        "memory_stores": stores,
        "sha_rnds_count": sha_rnds,
        "sha_msg1_count": sha_msg1,
        "sha_msg2_count": sha_msg2,
        "total_sha_instructions": sha_rnds + sha_msg1 + sha_msg2,
        "shuffle_instructions": shuffles,
        "integer_instructions": integer_ops,
        "stack_pushes_in_loop": pushes,
        "stack_pops_in_loop": pops,
        "function_calls_in_loop": calls,
        "zero_spill": (spill_count == 0)
    }

def main():
    root = os.path.dirname(os.path.abspath(__file__))
    kernels = [
        ("kernel_1way.asm", "1-Way Single Stream (MASM)"),
        ("kernel_variant_a.asm", "Variant A: Stage 25 Baseline 2-Way (MASM)"),
        ("kernel_variant_b.asm", "Variant B: Pipelined Schedule 2-Way (MASM)"),
        ("kernel_variant_c.asm", "Variant C: Compiler Intrinsics 2-Way (MSVC)"),
        ("kernel_variant_e.asm", "Variant E: Decoupled Lane 2-Way (MASM)"),
        ("kernel_3way.asm", "3-Way Concurrent (MSVC)"),
        ("kernel_4way.asm", "4-Way Interleaved (MASM)")
    ]

    results = {}
    print("=" * 95)
    print(f"{'Kernel':<35} | {'Stride':<6} | {'Instrs/H':<8} | {'Spills/H':<8} | {'SHA/H':<6} | {'Shuf/H':<6} | Zero Spill")
    print("-" * 95)

    for filename, name in kernels:
        path = os.path.join(root, filename)
        if os.path.exists(path):
            data = analyze_asm_file(path, name)
            results[filename] = data
            print(f"{name:<35} | {data['stride_nonces']:<6} | {data['instructions_per_hash']:<8.1f} | {data['spills_per_hash']:<8.2f} | {data['total_sha_instructions']/data['stride_nonces']:<6.1f} | {data['shuffle_instructions']/data['stride_nonces']:<6.1f} | {data['zero_spill']}")
        else:
            print(f"File {filename} not found!")

    print("=" * 95)
    out_json = os.path.join(os.path.dirname(os.path.dirname(root)), "results", "stage26_100x", "attack1_hot_loop_audit.json")
    with open(out_json, "w") as f:
        json.dump({
            "experiment": "Attack 1 & Attack 3: Hot Loop Assembly & Interleaving Audit",
            "kernel_analysis": results
        }, f, indent=2)
    print(f"Saved hot loop analysis to {out_json}")

if __name__ == "__main__":
    main()
