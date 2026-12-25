"""
Script to generate kernel_sha_4way_B.asm from kernel_energy_opt.asm
Candidate B: Unrolled 4-Way SHA-NI Pipeline with Fused Tables & Zero Stack Spills
"""

import os
import re

base_asm_path = r"d:\crypto2\FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.asm"
out_asm_path = r"d:\crypto2\kernel_sha_4way_B.asm"

with open(base_asm_path, "r") as f:
    lines = f.readlines()

# We need to find the loop start, the single 2-way iteration body, and loop next
# Let's inspect where eo_loop_start begins and ends
start_idx = -1
next_idx = -1
done_idx = -1

for idx, line in enumerate(lines):
    if "eo_loop_start:" in line:
        start_idx = idx
    elif "eo_loop_next:" in line:
        next_idx = idx
    elif "eo_loop_done:" in line:
        done_idx = idx

print(f"eo_loop_start at line {start_idx+1}")
print(f"eo_loop_next at line {next_idx+1}")
print(f"eo_loop_done at line {done_idx+1}")

# The single 2-way body is from start_idx + 1 to next_idx - 1
body_lines = lines[start_idx+1 : next_idx]

# In pair 0 (first pair), nonces are rsi and rsi + 1.
# In pair 1 (second pair), nonces are rsi + 2 and rsi + 3.
# Notice store offset in pair 0: rdi = rsi * 32 + r12
# In pair 1: rdi = (rsi + 2) * 32 + r12 = rsi * 32 + r12 + 64

# In pair 0, when out_digests is NULL, it should jump to pair1_start, not eo_loop_next!
pair0_code = "".join(body_lines).replace("jz eo_loop_next", "jz pair1_start")

# Create pair 1 by replacing rsi with rsi + 2 in nonce setup and store
pair1_lines = []
for line in body_lines:
    l = line
    if "lea eax, [r10 + rsi]" in l and "+ 1" not in l and "+ 2" not in l and "+ 3" not in l:
        l = l.replace("lea eax, [r10 + rsi]", "lea eax, [r10 + rsi + 2]")
    elif "lea eax, [r10 + rsi + 1]" in l:
        l = l.replace("lea eax, [r10 + rsi + 1]", "lea eax, [r10 + rsi + 3]")
    elif "mov rdi, rsi" in l:
        l = l.replace("mov rdi, rsi", "lea rdi, [rsi + 2]")
    pair1_lines.append(l)

pair1_code = "".join(pair1_lines)

# Tail code
tail_code = "".join(body_lines).replace("jz eo_loop_next", "jz b_loop_done")

# Now assemble full Candidate B
header = "".join(lines[:start_idx])
header = header.replace("masm_energy_opt_batch", "masm_sha_4way_B_batch")
header = header.replace("KERNEL_ENERGY_OPT.ASM", "KERNEL_SHA_4WAY_B.ASM - Candidate B: Unrolled 4-Way SHA-NI with Zero Spills")
header = header.replace("cmp r11d, 2\n    jb eo_loop_done\n    mov rbx, r11\n    dec rbx",
                        "cmp r11d, 4\n    jb b_tail_check\n    mov rbx, r11\n    sub rbx, 3")

loop_code = f"""
align 16
eo_loop_start:
    ; =========================================================================
    ; PAIR 0: Nonces (rsi, rsi + 1)
    ; =========================================================================
{pair0_code}

pair1_start:
    ; =========================================================================
    ; PAIR 1: Nonces (rsi + 2, rsi + 3)
    ; =========================================================================
{pair1_code}

eo_loop_next:
    add rsi, 4
    cmp rsi, rbx
    jbe eo_loop_start

b_tail_check:
    ; Check if 2 or 3 nonces remain
    mov rax, r11
    sub rax, rsi
    cmp rax, 2
    jb b_loop_done

    ; Execute remainder 2 nonces (pair 0)
    mov rbx, rsi
    inc rbx
{tail_code}
    add rsi, 2

b_loop_done:
"""

trailer = "".join(lines[done_idx:])
trailer = trailer.replace("eo_loop_done:", "; cleanup and return\n")
trailer = trailer.replace("masm_energy_opt_batch endp", "masm_sha_4way_B_batch endp")

full_asm = header + loop_code + trailer

with open(out_asm_path, "w") as f:
    f.write(full_asm)

print(f"Generated {out_asm_path} ({len(full_asm)} bytes)")
