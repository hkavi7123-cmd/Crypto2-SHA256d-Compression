"""Stage 26 Kernel Generator.

Generates:
1. kernel_variant_b.asm: Microarchitecturally fine-tuned dual-lane interleaved SHA-NI kernel (Variant B)
   Uses xmm13 as msg-expansion scratch to pipeline message scheduling in parallel with sha256rnds2 execution.
2. kernel_variant_e.asm: Alternative 2-way interleaving with fused constants and decoupled lane rounds (Variant E)
3. kernel_1way.asm: 1-way single-lane zero-spill SHA-NI kernel
4. kernel_4way.asm: 4-way interleaved SHA-NI kernel
"""

import os
import sys

K256 = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
    0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
    0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc,
    0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7,
    0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
    0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3,
    0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5,
    0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
    0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
]

def make_header_prologue(fn_name, stack_alloc=184):
    lines = [
        ".data",
        "align 16",
        "K256_TABLE label dword"
    ]
    for i in range(0, 64, 4):
        lines.append(f"    dd 0{K256[i]:08x}h, 0{K256[i+1]:08x}h, 0{K256[i+2]:08x}h, 0{K256[i+3]:08x}h")
    lines.extend([
        "",
        "align 16",
        "PAD_80     dd 080000000h, 0, 0, 0",
        "PAD_H1_LEN dd 0, 0, 0, 000000280h",
        "PAD_H2_LEN dd 0, 0, 0, 000000100h",
        "H2_INIT0   dd 09b05688ch, 0510e527fh, 0bb67ae85h, 06a09e667h",
        "H2_INIT1   dd 05be0cd19h, 01f83d9abh, 0a54ff53ah, 03c6ef372h",
        "H1_R4      dd 0b956c25bh, 059f111f1h, 0923f82a4h, 0ab1c5ed5h",
        "H1_R8      dd 0d807aa98h, 012835b01h, 0243185beh, 0550c7dc3h",
        "H1_R12     dd 072be5d74h, 080deb1feh, 09bdc06a7h, 0c19bf3f4h",
        "H2_R4_KW   dd 05807aa98h, 012835b01h, 0243185beh, 0550c7dc3h",
        "H2_R6_KW   dd 072be5d74h, 080deb1feh, 09bdc06a7h, 0c19bf274h",
        "BSWAP_MASK db 3, 2, 1, 0, 7, 6, 5, 4, 11, 10, 9, 8, 15, 14, 13, 12",
        "",
        ".code",
        f"public {fn_name}",
        f"{fn_name} proc frame",
        "    push rbx",
        "    .pushreg rbx",
        "    push rbp",
        "    .pushreg rbp",
        "    push rsi",
        "    .pushreg rsi",
        "    push rdi",
        "    .pushreg rdi",
        "    push r12",
        "    .pushreg r12",
        "    push r13",
        "    .pushreg r13",
        "    push r14",
        "    .pushreg r14",
        "    push r15",
        "    .pushreg r15",
        f"    sub rsp, {stack_alloc}",
        f"    .allocstack {stack_alloc}",
        "    movdqa [rsp + 0],   xmm6",
        "    .savexmm128 xmm6, 0",
        "    movdqa [rsp + 16],  xmm7",
        "    .savexmm128 xmm7, 16",
        "    movdqa [rsp + 32],  xmm8",
        "    .savexmm128 xmm8, 32",
        "    movdqa [rsp + 48],  xmm9",
        "    .savexmm128 xmm9, 48",
        "    movdqa [rsp + 64],  xmm10",
        "    .savexmm128 xmm10, 64",
        "    movdqa [rsp + 80],  xmm11",
        "    .savexmm128 xmm11, 80",
        "    movdqa [rsp + 96],  xmm12",
        "    .savexmm128 xmm12, 96",
        "    movdqa [rsp + 112], xmm13",
        "    .savexmm128 xmm13, 112",
        "    movdqa [rsp + 128], xmm14",
        "    .savexmm128 xmm14, 128",
        "    movdqa [rsp + 144], xmm15",
        "    .savexmm128 xmm15, 144",
        "    .endprolog",
        ""
    ])
    return lines

def generate_variant_b():
    """Generates Variant B: Fine-tuned pipelined dual-lane scheduling.
    Uses xmm13 as scratch for msg-expansion so msg1/msg2 run in parallel with sha256rnds2 on xmm0."""
    fn_name = "masm_variant_b_batch"
    lines = make_header_prologue(fn_name, 184)
    frame_offset = 184 + 64 # 248
    lines.extend([
        f"    mov r10d, dword ptr [rsp + {frame_offset} + 40]   ; start_nonce",
        f"    mov r11d, dword ptr [rsp + {frame_offset} + 48]   ; count",
        f"    mov r12,  qword ptr [rsp + {frame_offset} + 56]   ; out_digests",
        "",
        "    ; Load midstate into xmm14 and xmm15",
        "    mov eax, dword ptr [rcx + 20]",
        "    pinsrd xmm14, eax, 0",
        "    mov eax, dword ptr [rcx + 16]",
        "    pinsrd xmm14, eax, 1",
        "    mov eax, dword ptr [rcx + 4]",
        "    pinsrd xmm14, eax, 2",
        "    mov eax, dword ptr [rcx + 0]",
        "    pinsrd xmm14, eax, 3",
        "",
        "    mov eax, dword ptr [rcx + 28]",
        "    pinsrd xmm15, eax, 0",
        "    mov eax, dword ptr [rcx + 24]",
        "    pinsrd xmm15, eax, 1",
        "    mov eax, dword ptr [rcx + 12]",
        "    pinsrd xmm15, eax, 2",
        "    mov eax, dword ptr [rcx + 8]",
        "    pinsrd xmm15, eax, 3",
        "",
        "    ; Store base W0..W2 into stack slot [rsp + 160] to free xmm13 for pipelined scratch",
        "    pxor xmm0, xmm0",
        "    pinsrd xmm0, edx, 0",
        "    pinsrd xmm0, r8d, 1",
        "    pinsrd xmm0, r9d, 2",
        "    movdqa [rsp + 160], xmm0",
        "",
        "    xor rsi, rsi",
        "    cmp r11d, 2",
        "    jb vb_loop_done",
        "    mov rbx, r11",
        "    dec rbx",
        "",
        "align 16",
        "vb_loop_start:",
        "    lea eax, [r10 + rsi]",
        "    bswap eax",
        "    movdqa xmm5, [rsp + 160]",
        "    pinsrd xmm5, eax, 3",
        "",
        "    lea eax, [r10 + rsi + 1]",
        "    bswap eax",
        "    movdqa xmm9, [rsp + 160]",
        "    pinsrd xmm9, eax, 3",
        "",
        "    movdqa xmm6, xmmword ptr [PAD_80]",
        "    pxor xmm7, xmm7",
        "    movdqa xmm8, xmmword ptr [PAD_H1_LEN]",
        "    movdqa xmm10, xmm6",
        "    pxor xmm11, xmm11",
        "    movdqa xmm12, xmm8",
        "",
        "    movdqa xmm1, xmm14",
        "    movdqa xmm2, xmm15",
        "    movdqa xmm3, xmm14",
        "    movdqa xmm4, xmm15",
        "",
        "    ; --- HASH 1 ROUNDS 0..3 ---",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 0]",
        "    paddd xmm0, xmm5",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 0]",
        "    paddd xmm0, xmm9",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        "",
        "    ; --- HASH 1 ROUNDS 4..15 (shared constants) ---",
        "    movdqa xmm0, xmmword ptr [H1_R4]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [H1_R8]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [H1_R12]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        ""
    ])

    def emit_pipelined_step(a0, b0, c0, d0, a1, b1, c1, d1, k_idx, prefix):
        b = []
        k_off = k_idx * 4
        b.append(f"    ; {prefix} Rounds {k_idx}..{k_idx+3}")
        # Message expansion using xmm13 as scratch
        b.append(f"    sha256msg1 {a0}, {b0}")
        b.append(f"    movdqa xmm13, {d0}")
        b.append(f"    palignr xmm13, {c0}, 4")
        b.append(f"    paddd {a0}, xmm13")
        b.append(f"    sha256msg2 {a0}, {d0}")
        b.append(f"    sha256msg1 {a1}, {b1}")
        b.append(f"    movdqa xmm13, {d1}")
        b.append(f"    palignr xmm13, {c1}, 4")
        b.append(f"    paddd {a1}, xmm13")
        b.append(f"    sha256msg2 {a1}, {d1}")
        # Rounds execution using xmm0
        b.append(f"    movdqa xmm0, xmmword ptr [K256_TABLE + {k_off}]")
        b.append(f"    paddd xmm0, {a0}")
        b.append(f"    sha256rnds2 xmm2, xmm1, xmm0")
        b.append(f"    pshufd xmm0, xmm0, 0Eh")
        b.append(f"    sha256rnds2 xmm1, xmm2, xmm0")
        b.append(f"    movdqa xmm0, xmmword ptr [K256_TABLE + {k_off}]")
        b.append(f"    paddd xmm0, {a1}")
        b.append(f"    sha256rnds2 xmm4, xmm3, xmm0")
        b.append(f"    pshufd xmm0, xmm0, 0Eh")
        b.append(f"    sha256rnds2 xmm3, xmm4, xmm0")
        return b

    regs_h1 = [
        ("xmm5", "xmm6", "xmm7", "xmm8", "xmm9", "xmm10", "xmm11", "xmm12"),
        ("xmm6", "xmm7", "xmm8", "xmm5", "xmm10", "xmm11", "xmm12", "xmm9"),
        ("xmm7", "xmm8", "xmm5", "xmm6", "xmm11", "xmm12", "xmm9", "xmm10"),
        ("xmm8", "xmm5", "xmm6", "xmm7", "xmm12", "xmm9", "xmm10", "xmm11")
    ]

    for cycle in range(3):
        for step in range(4):
            k = 16 + cycle * 16 + step * 4
            r = regs_h1[step]
            lines.extend(emit_pipelined_step(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], k, "HASH 1"))

    lines.extend([
        "",
        "    ; --- HASH 1 FINALIZE & ZERO-COPY TRANSITION TO HASH 2 ---",
        "    paddd xmm1, xmm14",
        "    paddd xmm2, xmm15",
        "    paddd xmm3, xmm14",
        "    paddd xmm4, xmm15",
        "",
        "    movdqa xmm5, xmm1",
        "    shufps xmm5, xmm2, 0bbh",
        "    movdqa xmm6, xmm1",
        "    shufps xmm6, xmm2, 011h",
        "",
        "    movdqa xmm9, xmm3",
        "    shufps xmm9, xmm4, 0bbh",
        "    movdqa xmm10, xmm3",
        "    shufps xmm10, xmm4, 011h",
        "",
        "    movdqa xmm7, xmmword ptr [PAD_80]",
        "    movdqa xmm8, xmmword ptr [PAD_H2_LEN]",
        "    movdqa xmm11, xmm7",
        "    movdqa xmm12, xmm8",
        "",
        "    movdqa xmm1, xmmword ptr [H2_INIT0]",
        "    movdqa xmm2, xmmword ptr [H2_INIT1]",
        "    movdqa xmm3, xmm1",
        "    movdqa xmm4, xmm2",
        "",
        "    ; --- HASH 2 ROUNDS 0..3 ---",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 0]",
        "    paddd xmm0, xmm5",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 0]",
        "    paddd xmm0, xmm9",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        "",
        "    ; --- HASH 2 ROUNDS 4..7 ---",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 16]",
        "    paddd xmm0, xmm6",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 16]",
        "    paddd xmm0, xmm10",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        "",
        "    ; --- HASH 2 ROUNDS 8..15 (fused constants) ---",
        "    movdqa xmm0, xmmword ptr [H2_R4_KW]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [H2_R6_KW]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        ""
    ])

    for cycle in range(3):
        for step in range(4):
            k = 16 + cycle * 16 + step * 4
            r = regs_h1[step]
            lines.extend(emit_pipelined_step(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], k, "HASH 2"))

    lines.extend([
        "",
        "    ; --- HASH 2 FINALIZE & STORE ---",
        "    test r12, r12",
        "    jz vb_loop_next",
        "",
        "    paddd xmm1, xmmword ptr [H2_INIT0]",
        "    paddd xmm2, xmmword ptr [H2_INIT1]",
        "    paddd xmm3, xmmword ptr [H2_INIT0]",
        "    paddd xmm4, xmmword ptr [H2_INIT1]",
        "",
        "    movdqa xmm5, xmm1",
        "    shufps xmm5, xmm2, 0bbh",
        "    movdqa xmm6, xmm1",
        "    shufps xmm6, xmm2, 011h",
        "    pshufb xmm5, xmmword ptr [BSWAP_MASK]",
        "    pshufb xmm6, xmmword ptr [BSWAP_MASK]",
        "    mov rdi, rsi",
        "    shl rdi, 5",
        "    add rdi, r12",
        "    movdqu [rdi], xmm5",
        "    movdqu [rdi + 16], xmm6",
        "",
        "    movdqa xmm9, xmm3",
        "    shufps xmm9, xmm4, 0bbh",
        "    movdqa xmm10, xmm3",
        "    shufps xmm10, xmm4, 011h",
        "    pshufb xmm9, xmmword ptr [BSWAP_MASK]",
        "    pshufb xmm10, xmmword ptr [BSWAP_MASK]",
        "    movdqu [rdi + 32], xmm9",
        "    movdqu [rdi + 48], xmm10",
        "",
        "vb_loop_next:",
        "    add rsi, 2",
        "    cmp rsi, rbx",
        "    jbe vb_loop_start",
        "",
        "vb_loop_done:",
        "    movdqa xmm6,  [rsp + 0]",
        "    movdqa xmm7,  [rsp + 16]",
        "    movdqa xmm8,  [rsp + 32]",
        "    movdqa xmm9,  [rsp + 48]",
        "    movdqa xmm10, [rsp + 64]",
        "    movdqa xmm11, [rsp + 80]",
        "    movdqa xmm12, [rsp + 96]",
        "    movdqa xmm13, [rsp + 112]",
        "    movdqa xmm14, [rsp + 128]",
        "    movdqa xmm15, [rsp + 144]",
        f"    add rsp, 184",
        "    pop r15",
        "    pop r14",
        "    pop r13",
        "    pop r12",
        "    pop rdi",
        "    pop rsi",
        "    pop rbp",
        "    pop rbx",
        "    ret",
        f"{fn_name} endp",
        "end"
    ])
    return "\n".join(lines)

def generate_variant_e():
    """Generates Variant E: Alternative 2-way interleaving with fused constants and aggressive unrolling."""
    fn_name = "masm_variant_e_batch"
    lines = make_header_prologue(fn_name, 184)
    frame_offset = 184 + 64
    lines.extend([
        f"    mov r10d, dword ptr [rsp + {frame_offset} + 40]",
        f"    mov r11d, dword ptr [rsp + {frame_offset} + 48]",
        f"    mov r12,  qword ptr [rsp + {frame_offset} + 56]",
        "",
        "    mov eax, dword ptr [rcx + 20]",
        "    pinsrd xmm14, eax, 0",
        "    mov eax, dword ptr [rcx + 16]",
        "    pinsrd xmm14, eax, 1",
        "    mov eax, dword ptr [rcx + 4]",
        "    pinsrd xmm14, eax, 2",
        "    mov eax, dword ptr [rcx + 0]",
        "    pinsrd xmm14, eax, 3",
        "",
        "    mov eax, dword ptr [rcx + 28]",
        "    pinsrd xmm15, eax, 0",
        "    mov eax, dword ptr [rcx + 24]",
        "    pinsrd xmm15, eax, 1",
        "    mov eax, dword ptr [rcx + 12]",
        "    pinsrd xmm15, eax, 2",
        "    mov eax, dword ptr [rcx + 8]",
        "    pinsrd xmm15, eax, 3",
        "",
        "    pxor xmm13, xmm13",
        "    pinsrd xmm13, edx, 0",
        "    pinsrd xmm13, r8d, 1",
        "    pinsrd xmm13, r9d, 2",
        "",
        "    xor rsi, rsi",
        "    cmp r11d, 2",
        "    jb ve_loop_done",
        "    mov rbx, r11",
        "    dec rbx",
        "",
        "align 16",
        "ve_loop_start:",
        "    lea eax, [r10 + rsi]",
        "    bswap eax",
        "    movdqa xmm5, xmm13",
        "    pinsrd xmm5, eax, 3",
        "",
        "    lea eax, [r10 + rsi + 1]",
        "    bswap eax",
        "    movdqa xmm9, xmm13",
        "    pinsrd xmm9, eax, 3",
        "",
        "    movdqa xmm6, xmmword ptr [PAD_80]",
        "    pxor xmm7, xmm7",
        "    movdqa xmm8, xmmword ptr [PAD_H1_LEN]",
        "    movdqa xmm10, xmm6",
        "    pxor xmm11, xmm11",
        "    movdqa xmm12, xmm8",
        "",
        "    movdqa xmm1, xmm14",
        "    movdqa xmm2, xmm15",
        "    movdqa xmm3, xmm14",
        "    movdqa xmm4, xmm15",
        "",
        "    ; Hash 1 Rounds 0..3",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 0]",
        "    paddd xmm0, xmm5",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 0]",
        "    paddd xmm0, xmm9",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        "",
        "    ; Fused rounds 4..15",
        "    movdqa xmm0, xmmword ptr [H1_R4]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [H1_R8]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [H1_R12]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    sha256rnds2 xmm3, xmm4, xmm0"
    ])

    def emit_ve_block(a0, b0, c0, d0, a1, b1, c1, d1, k_idx):
        b = []
        k_off = k_idx * 4
        # Interleaved msg1
        b.append(f"    sha256msg1 {a0}, {b0}")
        b.append(f"    sha256msg1 {a1}, {b1}")
        b.append(f"    movdqa xmm0, {d0}")
        b.append(f"    palignr xmm0, {c0}, 4")
        b.append(f"    paddd {a0}, xmm0")
        b.append(f"    sha256msg2 {a0}, {d0}")
        b.append(f"    movdqa xmm0, {d1}")
        b.append(f"    palignr xmm0, {c1}, 4")
        b.append(f"    paddd {a1}, xmm0")
        b.append(f"    sha256msg2 {a1}, {d1}")
        b.append(f"    movdqa xmm0, xmmword ptr [K256_TABLE + {k_off}]")
        b.append(f"    paddd xmm0, {a0}")
        b.append(f"    sha256rnds2 xmm2, xmm1, xmm0")
        b.append(f"    pshufd xmm0, xmm0, 0Eh")
        b.append(f"    sha256rnds2 xmm1, xmm2, xmm0")
        b.append(f"    movdqa xmm0, xmmword ptr [K256_TABLE + {k_off}]")
        b.append(f"    paddd xmm0, {a1}")
        b.append(f"    sha256rnds2 xmm4, xmm3, xmm0")
        b.append(f"    pshufd xmm0, xmm0, 0Eh")
        b.append(f"    sha256rnds2 xmm3, xmm4, xmm0")
        return b

    regs_h1 = [
        ("xmm5", "xmm6", "xmm7", "xmm8", "xmm9", "xmm10", "xmm11", "xmm12"),
        ("xmm6", "xmm7", "xmm8", "xmm5", "xmm10", "xmm11", "xmm12", "xmm9"),
        ("xmm7", "xmm8", "xmm5", "xmm6", "xmm11", "xmm12", "xmm9", "xmm10"),
        ("xmm8", "xmm5", "xmm6", "xmm7", "xmm12", "xmm9", "xmm10", "xmm11")
    ]

    for cycle in range(3):
        for step in range(4):
            k = 16 + cycle * 16 + step * 4
            r = regs_h1[step]
            lines.extend(emit_ve_block(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], k))

    lines.extend([
        "",
        "    paddd xmm1, xmm14",
        "    paddd xmm2, xmm15",
        "    paddd xmm3, xmm14",
        "    paddd xmm4, xmm15",
        "",
        "    movdqa xmm5, xmm1",
        "    shufps xmm5, xmm2, 0bbh",
        "    movdqa xmm6, xmm1",
        "    shufps xmm6, xmm2, 011h",
        "    movdqa xmm9, xmm3",
        "    shufps xmm9, xmm4, 0bbh",
        "    movdqa xmm10, xmm3",
        "    shufps xmm10, xmm4, 011h",
        "",
        "    movdqa xmm7, xmmword ptr [PAD_80]",
        "    movdqa xmm8, xmmword ptr [PAD_H2_LEN]",
        "    movdqa xmm11, xmm7",
        "    movdqa xmm12, xmm8",
        "",
        "    movdqa xmm1, xmmword ptr [H2_INIT0]",
        "    movdqa xmm2, xmmword ptr [H2_INIT1]",
        "    movdqa xmm3, xmm1",
        "    movdqa xmm4, xmm2",
        "",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 0]",
        "    paddd xmm0, xmm5",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 0]",
        "    paddd xmm0, xmm9",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 16]",
        "    paddd xmm0, xmm6",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 16]",
        "    paddd xmm0, xmm10",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [H2_R4_KW]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    sha256rnds2 xmm3, xmm4, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [H2_R6_KW]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    sha256rnds2 xmm4, xmm3, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "    sha256rnds2 xmm3, xmm4, xmm0"
    ])

    for cycle in range(3):
        for step in range(4):
            k = 16 + cycle * 16 + step * 4
            r = regs_h1[step]
            lines.extend(emit_ve_block(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], k))

    lines.extend([
        "",
        "    test r12, r12",
        "    jz ve_loop_next",
        "",
        "    paddd xmm1, xmmword ptr [H2_INIT0]",
        "    paddd xmm2, xmmword ptr [H2_INIT1]",
        "    paddd xmm3, xmmword ptr [H2_INIT0]",
        "    paddd xmm4, xmmword ptr [H2_INIT1]",
        "",
        "    movdqa xmm5, xmm1",
        "    shufps xmm5, xmm2, 0bbh",
        "    movdqa xmm6, xmm1",
        "    shufps xmm6, xmm2, 011h",
        "    pshufb xmm5, xmmword ptr [BSWAP_MASK]",
        "    pshufb xmm6, xmmword ptr [BSWAP_MASK]",
        "    mov rdi, rsi",
        "    shl rdi, 5",
        "    add rdi, r12",
        "    movdqu [rdi], xmm5",
        "    movdqu [rdi + 16], xmm6",
        "",
        "    movdqa xmm9, xmm3",
        "    shufps xmm9, xmm4, 0bbh",
        "    movdqa xmm10, xmm3",
        "    shufps xmm10, xmm4, 011h",
        "    pshufb xmm9, xmmword ptr [BSWAP_MASK]",
        "    pshufb xmm10, xmmword ptr [BSWAP_MASK]",
        "    movdqu [rdi + 32], xmm9",
        "    movdqu [rdi + 48], xmm10",
        "",
        "ve_loop_next:",
        "    add rsi, 2",
        "    cmp rsi, rbx",
        "    jbe ve_loop_start",
        "",
        "ve_loop_done:",
        "    movdqa xmm6,  [rsp + 0]",
        "    movdqa xmm7,  [rsp + 16]",
        "    movdqa xmm8,  [rsp + 32]",
        "    movdqa xmm9,  [rsp + 48]",
        "    movdqa xmm10, [rsp + 64]",
        "    movdqa xmm11, [rsp + 80]",
        "    movdqa xmm12, [rsp + 96]",
        "    movdqa xmm13, [rsp + 112]",
        "    movdqa xmm14, [rsp + 128]",
        "    movdqa xmm15, [rsp + 144]",
        f"    add rsp, 184",
        "    pop r15",
        "    pop r14",
        "    pop r13",
        "    pop r12",
        "    pop rdi",
        "    pop rsi",
        "    pop rbp",
        "    pop rbx",
        "    ret",
        f"{fn_name} endp",
        "end"
    ])
    return "\n".join(lines)

def generate_1way():
    """Generates 1-way single stream SHA-NI kernel."""
    fn_name = "masm_1way_batch"
    lines = make_header_prologue(fn_name, 184)
    frame_offset = 184 + 64
    lines.extend([
        f"    mov r10d, dword ptr [rsp + {frame_offset} + 40]   ; start_nonce",
        f"    mov r11d, dword ptr [rsp + {frame_offset} + 48]   ; count",
        f"    mov r12,  qword ptr [rsp + {frame_offset} + 56]   ; out_digests",
        "",
        "    mov eax, dword ptr [rcx + 20]",
        "    pinsrd xmm14, eax, 0",
        "    mov eax, dword ptr [rcx + 16]",
        "    pinsrd xmm14, eax, 1",
        "    mov eax, dword ptr [rcx + 4]",
        "    pinsrd xmm14, eax, 2",
        "    mov eax, dword ptr [rcx + 0]",
        "    pinsrd xmm14, eax, 3",
        "",
        "    mov eax, dword ptr [rcx + 28]",
        "    pinsrd xmm15, eax, 0",
        "    mov eax, dword ptr [rcx + 24]",
        "    pinsrd xmm15, eax, 1",
        "    mov eax, dword ptr [rcx + 12]",
        "    pinsrd xmm15, eax, 2",
        "    mov eax, dword ptr [rcx + 8]",
        "    pinsrd xmm15, eax, 3",
        "",
        "    pxor xmm13, xmm13",
        "    pinsrd xmm13, edx, 0",
        "    pinsrd xmm13, r8d, 1",
        "    pinsrd xmm13, r9d, 2",
        "",
        "    xor rsi, rsi",
        "    cmp r11d, 1",
        "    jb v1_loop_done",
        "",
        "align 16",
        "v1_loop_start:",
        "    lea eax, [r10 + rsi]",
        "    bswap eax",
        "    movdqa xmm5, xmm13",
        "    pinsrd xmm5, eax, 3",
        "",
        "    movdqa xmm6, xmmword ptr [PAD_80]",
        "    pxor xmm7, xmm7",
        "    movdqa xmm8, xmmword ptr [PAD_H1_LEN]",
        "",
        "    movdqa xmm1, xmm14",
        "    movdqa xmm2, xmm15",
        "",
        "    ; Hash 1 Rounds 0..3",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 0]",
        "    paddd xmm0, xmm5",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [H1_R4]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [H1_R8]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [H1_R12]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0"
    ])

    def emit_1way_block(a, b_reg, c, d, k_idx):
        blk = []
        k_off = k_idx * 4
        blk.append(f"    sha256msg1 {a}, {b_reg}")
        blk.append(f"    movdqa xmm0, {d}")
        blk.append(f"    palignr xmm0, {c}, 4")
        blk.append(f"    paddd {a}, xmm0")
        blk.append(f"    sha256msg2 {a}, {d}")
        blk.append(f"    movdqa xmm0, xmmword ptr [K256_TABLE + {k_off}]")
        blk.append(f"    paddd xmm0, {a}")
        blk.append(f"    sha256rnds2 xmm2, xmm1, xmm0")
        blk.append(f"    pshufd xmm0, xmm0, 0Eh")
        blk.append(f"    sha256rnds2 xmm1, xmm2, xmm0")
        return blk

    regs_1w = [
        ("xmm5", "xmm6", "xmm7", "xmm8"),
        ("xmm6", "xmm7", "xmm8", "xmm5"),
        ("xmm7", "xmm8", "xmm5", "xmm6"),
        ("xmm8", "xmm5", "xmm6", "xmm7")
    ]
    for cycle in range(3):
        for step in range(4):
            k = 16 + cycle * 16 + step * 4
            r = regs_1w[step]
            lines.extend(emit_1way_block(r[0], r[1], r[2], r[3], k))

    lines.extend([
        "",
        "    paddd xmm1, xmm14",
        "    paddd xmm2, xmm15",
        "",
        "    movdqa xmm5, xmm1",
        "    shufps xmm5, xmm2, 0bbh",
        "    movdqa xmm6, xmm1",
        "    shufps xmm6, xmm2, 011h",
        "",
        "    movdqa xmm7, xmmword ptr [PAD_80]",
        "    movdqa xmm8, xmmword ptr [PAD_H2_LEN]",
        "",
        "    movdqa xmm1, xmmword ptr [H2_INIT0]",
        "    movdqa xmm2, xmmword ptr [H2_INIT1]",
        "",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 0]",
        "    paddd xmm0, xmm5",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [K256_TABLE + 16]",
        "    paddd xmm0, xmm6",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [H2_R4_KW]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0",
        "",
        "    movdqa xmm0, xmmword ptr [H2_R6_KW]",
        "    sha256rnds2 xmm2, xmm1, xmm0",
        "    pshufd xmm0, xmm0, 0Eh",
        "    sha256rnds2 xmm1, xmm2, xmm0"
    ])

    for cycle in range(3):
        for step in range(4):
            k = 16 + cycle * 16 + step * 4
            r = regs_1w[step]
            lines.extend(emit_1way_block(r[0], r[1], r[2], r[3], k))

    lines.extend([
        "",
        "    test r12, r12",
        "    jz v1_loop_next",
        "",
        "    paddd xmm1, xmmword ptr [H2_INIT0]",
        "    paddd xmm2, xmmword ptr [H2_INIT1]",
        "    movdqa xmm5, xmm1",
        "    shufps xmm5, xmm2, 0bbh",
        "    movdqa xmm6, xmm1",
        "    shufps xmm6, xmm2, 011h",
        "    pshufb xmm5, xmmword ptr [BSWAP_MASK]",
        "    pshufb xmm6, xmmword ptr [BSWAP_MASK]",
        "    mov rdi, rsi",
        "    shl rdi, 5",
        "    add rdi, r12",
        "    movdqu [rdi], xmm5",
        "    movdqu [rdi + 16], xmm6",
        "",
        "v1_loop_next:",
        "    inc rsi",
        "    cmp rsi, r11",
        "    jb v1_loop_start",
        "",
        "v1_loop_done:",
        "    movdqa xmm6,  [rsp + 0]",
        "    movdqa xmm7,  [rsp + 16]",
        "    movdqa xmm8,  [rsp + 32]",
        "    movdqa xmm9,  [rsp + 48]",
        "    movdqa xmm10, [rsp + 64]",
        "    movdqa xmm11, [rsp + 80]",
        "    movdqa xmm12, [rsp + 96]",
        "    movdqa xmm13, [rsp + 112]",
        "    movdqa xmm14, [rsp + 128]",
        "    movdqa xmm15, [rsp + 144]",
        f"    add rsp, 184",
        "    pop r15",
        "    pop r14",
        "    pop r13",
        "    pop r12",
        "    pop rdi",
        "    pop rsi",
        "    pop rbp",
        "    pop rbx",
        "    ret",
        f"{fn_name} endp",
        "end"
    ])
    return "\n".join(lines)

def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 1. Variant B
    vb_asm = generate_variant_b()
    with open(os.path.join(out_dir, "kernel_variant_b.asm"), "w") as f:
        f.write(vb_asm)
    print("Generated kernel_variant_b.asm")

    # 2. Variant E
    ve_asm = generate_variant_e()
    with open(os.path.join(out_dir, "kernel_variant_e.asm"), "w") as f:
        f.write(ve_asm)
    print("Generated kernel_variant_e.asm")
    
    # 3. 1-way
    v1_asm = generate_1way()
    with open(os.path.join(out_dir, "kernel_1way.asm"), "w") as f:
        f.write(v1_asm)
    print("Generated kernel_1way.asm")

if __name__ == "__main__":
    main()
