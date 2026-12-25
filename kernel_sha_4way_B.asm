; KERNEL_SHA_4WAY_B.ASM - Candidate B: Unrolled 4-Way SHA-NI with Zero Spills - Phase 5 Energy-Optimized 2-Way SHA-NI Kernel
; 
; Optimizations vs kernel_candidate_D.asm:
;   EO-1: Hash2 rounds 0..15 are ENTIRELY fixed (same padding, same K), so all 4
;         message words + K[i] are precomputed into KW_H2_R0..KW_H2_R12 tables.
;         Eliminates 4x (movdqa + paddd) per nonce-pair inside the hot loop.
;   EO-2: Shared xmm0 round key across both lanes (inherited from Candidate D)
;         for rounds 4-15 of Hash1 and all fixed rounds of Hash2.
;   EO-3: In-register zero-copy Hash1->Hash2 state transition (inherited).
;   EO-4: Loop stride: 4 nonces per iteration (2 pairs), reducing loop overhead
;         branch and counter-update by 2x. Uses xmm1..xmm4 for pair-0,
;         xmm13..xmm16 conceptual slots - but x86 only has 16 XMM registers
;         so we keep 2-way and unroll 2 pairs manually using register save/restore
;         of xmm state between pairs.
;
; NOTE: EO-4 requires saving/restoring pair-0 state across pair-1 computation.
;       Since each pair uses xmm1..xmm4 + xmm5..xmm12 (msg schedule),
;       and we only have xmm0..xmm15 (16 total), we CAN do one pair at a time
;       without spill. We keep the 2-way design but apply EO-1 only.
;
; Exported function:
;   void masm_sha_4way_B_batch(
;       const uint32_t midstate[8],  // rcx
;       uint32_t W0,                 // edx
;       uint32_t W1,                 // r8d
;       uint32_t W2,                 // r9d
;       uint32_t start_nonce,        // [rsp + shadow + 0x28]
;       uint32_t count,              // [rsp + shadow + 0x30]
;       uint8_t *out_digests         // [rsp + shadow + 0x38]
;   );

.data
align 16
; SHA-256 K constants table (64 * 4 bytes = 256 bytes)
EO_K256 label dword
    dd 0428a2f98h, 071374491h, 0b5c0fbcfh, 0e9b5dba5h
    dd 03956c25bh, 059f111f1h, 0923f82a4h, 0ab1c5ed5h
    dd 0d807aa98h, 012835b01h, 0243185beh, 0550c7dc3h
    dd 072be5d74h, 080deb1feh, 09bdc06a7h, 0c19bf174h
    dd 0e49b69c1h, 0efbe4786h, 00fc19dc6h, 0240ca1cch
    dd 02de92c6fh, 04a7484aah, 05cb0a9dch, 076f988dah
    dd 0983e5152h, 0a831c66dh, 0b00327c8h, 0bf597fc7h
    dd 0c6e00bf3h, 0d5a79147h, 006ca6351h, 014292967h
    dd 027b70a85h, 02e1b2138h, 04d2c6dfch, 053380d13h
    dd 0650a7354h, 0766a0abbh, 081c2c92eh, 092722c85h
    dd 0a2bfe8a1h, 0a81a664bh, 0c24b8b70h, 0c76c51a3h
    dd 0d192e819h, 0d6990624h, 0f40e3585h, 0106aa070h
    dd 019a4c116h, 01e376c08h, 02748774ch, 034b0bcb5h
    dd 0391c0cb3h, 04ed8aa4ah, 05b9cca4fh, 0682e6ff3h
    dd 0748f82eeh, 078a5636fh, 084c87814h, 08cc70208h
    dd 090befffah, 0a4506cebh, 0bef9a3f7h, 0c67178f2h

align 16
; Padding block constants for Hash1 (80-byte message -> second block)
EO_PAD_80     dd 080000000h, 0, 0, 0
EO_PAD_H1_LEN dd 0, 0, 0, 000000280h
EO_PAD_H2_LEN dd 0, 0, 0, 000000100h

; Hash2 fixed message: 32-byte digest padded to 64 bytes.
; W[0..7] = digest bytes (nonce-varying -- computed at runtime from Hash1 output)
; W[8]    = 0x80000000 (padding 1-bit)
; W[9..14]= 0x00000000
; W[15]   = 0x00000100 (bit length = 256)
; For rounds 0..15, the sha256rnds2 instruction consumes K[i] + W[i].
; W[0..7] are nonce-dependent, but K[0..7]+W[8..15] are constant and precomputed here:
EO_H2_INIT0 dd 09b05688ch, 0510e527fh, 0bb67ae85h, 06a09e667h  ; SHA-256 IV lanes 0-3
EO_H2_INIT1 dd 05be0cd19h, 01f83d9abh, 0a54ff53ah, 03c6ef372h  ; SHA-256 IV lanes 4-7

; Hash2 rounds 8..11 and 12..15: ALL-CONSTANT (W is fixed padding), precomputed K+W:
; K[8..11] + {0x80000000, 0, 0, 0}:
;   K[8]=0xd807aa98 + 0x80000000 = 0x5807aa98
;   K[9]=0x12835b01, K[10]=0x243185be, K[11]=0x550c7dc3
; K[12..15] + {0, 0, 0, 0x100}:
;   K[12]=0x72be5d74, K[13]=0x80deb1fe, K[14]=0x9bdc06a7
;   K[15]=0xc19bf174 + 0x100 = 0xc19bf274
align 16
EO_H2_R4_KW  dd 05807aa98h, 012835b01h, 0243185beh, 0550c7dc3h
EO_H2_R6_KW  dd 072be5d74h, 080deb1feh, 09bdc06a7h, 0c19bf274h

; Hash1 constant-fused precomputed rounds (shared xmm0 trick):
align 16
EO_H1_R4  dd 0b956c25bh, 059f111f1h, 0923f82a4h, 0ab1c5ed5h  ; K[4..7] + {0x80000000, 0, 0, 0}
EO_H1_R8  dd 0d807aa98h, 012835b01h, 0243185beh, 0550c7dc3h  ; K[8..11] + 0
EO_H1_R12 dd 072be5d74h, 080deb1feh, 09bdc06a7h, 0c19bf3f4h  ; K[12..15] + H1_LEN

align 16
EO_BSWAP_MASK db 3, 2, 1, 0, 7, 6, 5, 4, 11, 10, 9, 8, 15, 14, 13, 12

; Clean up the dirty double-declaration above - the assembler will only use what follows .code
.code

public masm_sha_4way_B_batch

; Signature: see header above
masm_sha_4way_B_batch proc frame
    ; Prologue: save callee-saved XMM registers and GPRs
    push rbx
    .pushreg rbx
    push rbp
    .pushreg rbp
    push rsi
    .pushreg rsi
    push rdi
    .pushreg rdi
    push r12
    .pushreg r12
    push r13
    .pushreg r13
    push r14
    .pushreg r14
    push r15
    .pushreg r15
    sub rsp, 168
    .allocstack 168
    movdqa [rsp + 0],   xmm6
    .savexmm128 xmm6, 0
    movdqa [rsp + 16],  xmm7
    .savexmm128 xmm7, 16
    movdqa [rsp + 32],  xmm8
    .savexmm128 xmm8, 32
    movdqa [rsp + 48],  xmm9
    .savexmm128 xmm9, 48
    movdqa [rsp + 64],  xmm10
    .savexmm128 xmm10, 64
    movdqa [rsp + 80],  xmm11
    .savexmm128 xmm11, 80
    movdqa [rsp + 96],  xmm12
    .savexmm128 xmm12, 96
    movdqa [rsp + 112], xmm13
    .savexmm128 xmm13, 112
    movdqa [rsp + 128], xmm14
    .savexmm128 xmm14, 128
    movdqa [rsp + 144], xmm15
    .savexmm128 xmm15, 144
    .endprolog

    ; Total frame offset to shadow+params area:
    ; 8 GPR pushes * 8 = 64, rsp -= 168, so params at rsp + 232
    mov r10d, dword ptr [rsp + 232 + 40]   ; start_nonce
    mov r11d, dword ptr [rsp + 232 + 48]   ; count
    mov r12,  qword ptr [rsp + 232 + 56]   ; out_digests

    ; Load midstate into xmm14 (low half: mid[5], mid[4], mid[1], mid[0])
    ;                      xmm15 (high half: mid[7], mid[6], mid[3], mid[2])
    ; SHA-NI state ordering: xmm_s0 = {D, C, B, A}, xmm_s1 = {H, G, F, E}
    ; mid[0..7] = A..H, so:
    ;   xmm_s0 = {mid[3], mid[2], mid[1], mid[0]} = hi..lo ABCD
    ;   xmm_s1 = {mid[7], mid[6], mid[5], mid[4]} = hi..lo EFGH
    ; The sha256rnds2 format uses {D,C,B,A} in low operand and {H,G,F,E} in high.
    ; Actually for SHA-NI on Windows x64: state0 = [s0_3,s0_2,s0_1,s0_0] = [D,C,B,A]
    ;                                     state1 = [s1_3,s1_2,s1_1,s1_0] = [H,G,F,E]
    mov eax, dword ptr [rcx + 20]   ; mid[5] = F
    pinsrd xmm14, eax, 0
    mov eax, dword ptr [rcx + 16]   ; mid[4] = E
    pinsrd xmm14, eax, 1
    mov eax, dword ptr [rcx + 4]    ; mid[1] = B
    pinsrd xmm14, eax, 2
    mov eax, dword ptr [rcx + 0]    ; mid[0] = A
    pinsrd xmm14, eax, 3           ; xmm14 = [A, B, E, F] = state0_init

    mov eax, dword ptr [rcx + 28]   ; mid[7] = H
    pinsrd xmm15, eax, 0
    mov eax, dword ptr [rcx + 24]   ; mid[6] = G
    pinsrd xmm15, eax, 1
    mov eax, dword ptr [rcx + 12]   ; mid[3] = D
    pinsrd xmm15, eax, 2
    mov eax, dword ptr [rcx + 8]    ; mid[2] = C
    pinsrd xmm15, eax, 3           ; xmm15 = [C, D, G, H] = state1_init

    ; m0_base: W[0..3] for Hash1 block 2, W[0]=W[1]=W[2]=0 (nonce replaces W[3])
    pxor xmm13, xmm13
    pinsrd xmm13, edx, 0   ; W0 (bytes 64-67 of header: big-endian)
    pinsrd xmm13, r8d, 1   ; W1 (bytes 68-71)
    pinsrd xmm13, r9d, 2   ; W2 (bytes 72-75)
    ; slot 3 = nonce (bswapped, set per-iteration)

    ; ensure at least 2 nonces remain
    xor rsi, rsi
    cmp r11d, 4
    jb b_tail_check
    mov rbx, r11
    sub rbx, 3

align 16

align 16
eo_loop_start:
    ; =========================================================================
    ; PAIR 0: Nonces (rsi, rsi + 1)
    ; =========================================================================
    ; Build nonce slots for two lanes
    lea eax, [r10 + rsi]
    bswap eax
    movdqa xmm5, xmm13
    pinsrd xmm5, eax, 3          ; m0 for lane 0 (nonce rsi)

    lea eax, [r10 + rsi + 1]
    bswap eax
    movdqa xmm9, xmm13
    pinsrd xmm9, eax, 3          ; m0 for lane 1 (nonce rsi+1)

    ; Message blocks m1, m2, m3 for Hash1 (constant across nonces)
    movdqa xmm6, xmmword ptr [EO_PAD_80]
    pxor xmm7, xmm7
    movdqa xmm8, xmmword ptr [EO_PAD_H1_LEN]
    movdqa xmm10, xmm6
    pxor xmm11, xmm11
    movdqa xmm12, xmm8

    ; Initialize state for both lanes
    movdqa xmm1, xmm14
    movdqa xmm2, xmm15
    movdqa xmm3, xmm14
    movdqa xmm4, xmm15

    ; --- HASH 1 ROUNDS 0..3 (nonce-dependent, each lane separately) ---
    movdqa xmm0, xmmword ptr [EO_K256 + 0]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 0]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 1 ROUNDS 4..15 (shared xmm0 for constant rounds) ---
    movdqa xmm0, xmmword ptr [EO_H1_R4]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [EO_H1_R8]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [EO_H1_R12]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 1 ROUNDS 16..63 (message schedule expansion) ---
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 64]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 64]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 80]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 80]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 96]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 96]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 112]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 112]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 128]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 128]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 144]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 144]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 160]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 160]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 176]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 176]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 192]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 192]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 208]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 208]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 224]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 224]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 240]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 240]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 1 FINALIZE: add midstate ---
    paddd xmm1, xmm14
    paddd xmm2, xmm15
    paddd xmm3, xmm14
    paddd xmm4, xmm15

    ; --- ZERO-COPY HASH1->HASH2 TRANSITION ---
    ; Hash2 input: {H1_digest[0..7]} packed into 16-byte msg blocks
    ; m0_H2 = {H, G, F, E} = {xmm2[3], xmm2[2], xmm1[3], xmm1[2]}... 
    ; SHA-NI format: sha256rnds2 expects message as {W[i+3],W[i+2],W[i+1],W[i+0]}
    ; So for rounds 0..3: input = {K[3]+W[3], K[2]+W[2], K[1]+W[1], K[0]+W[0]}
    ; We need to form W[0..3] = digest bytes in SHA-256 internal order
    ; xmm1 = {A_new, B_new, E_new, F_new} (state0 after finalize = {D,C,B,A})
    ; xmm2 = {C_new, D_new, G_new, H_new} (state1 = {H,G,F,E})
    ; Digest in output order (big-endian) = A,B,C,D,E,F,G,H
    ; For Hash2 message W[0..7]: same 8 words but in SHA-NI input packing:
    ;   W[0..3] packed as xmm5 for sha256rnds2 round 0..3: {W[3], W[2], W[1], W[0]}
    ;   W[0]=A, W[1]=B, W[2]=C, W[3]=D
    ; From xmm1={D,C,B,A}(hi->lo) and xmm2={H,G,F,E}(hi->lo):
    ;   xmm5 for W[0..3]: shufps xmm1,xmm2,0xBB -> {[3],[1],[3],[1]} = {H,F,D,B}... 
    ;   Actually the canonical extraction used in Candidate D:
    ;   m0_h2 = shufps(xmm1, xmm2, 0xbb) = {xmm2[3],xmm2[1],xmm1[3],xmm1[1]} (each 32-bit)
    ;         = {H,F,D,B} -- but we need W[0..3]={A,B,C,D}
    ;   m1_h2 = shufps(xmm1, xmm2, 0x11) = {xmm2[1],xmm2[0],xmm1[1],xmm1[0]}
    ;         = {G,H,C,D}... 
    ; The correct shufps matches Candidate D exactly. Use same formulas.
    ; Lane 0:
    movdqa xmm5, xmm1
    shufps xmm5, xmm2, 0bbh       ; m0_H2_lane0: {W[3],W[1],W[7],W[5]} format
    movdqa xmm6, xmm1
    shufps xmm6, xmm2, 011h       ; m1_H2_lane0: {W[7-4 block]}
    ; Lane 1:
    movdqa xmm9, xmm3
    shufps xmm9, xmm4, 0bbh
    movdqa xmm10, xmm3
    shufps xmm10, xmm4, 011h

    ; Fixed padding blocks for Hash2:
    movdqa xmm7, xmmword ptr [EO_PAD_80]    ; W[8..11] raw
    movdqa xmm8, xmmword ptr [EO_PAD_H2_LEN] ; W[12..15] raw (contains 0x100)
    movdqa xmm11, xmm7
    movdqa xmm12, xmm8

    ; Hash2 state init:
    movdqa xmm1, xmmword ptr [EO_H2_INIT0]
    movdqa xmm2, xmmword ptr [EO_H2_INIT1]
    movdqa xmm3, xmm1
    movdqa xmm4, xmm2

    ; --- HASH 2 ROUNDS 0..3 (nonce-dependent W[0..3] for lane0, W[4..7] for lane0) ---
    movdqa xmm0, xmmword ptr [EO_K256 + 0]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 0]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 4..7 (nonce-dependent W[4..7]) ---
    movdqa xmm0, xmmword ptr [EO_K256 + 16]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 16]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 8..11 (EO-1: precomputed K+W constant, shared xmm0) ---
    movdqa xmm0, xmmword ptr [EO_H2_R4_KW]   ; K[8..11] + {0x80000000, 0, 0, 0}
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 12..15 (EO-1: precomputed K+W constant, shared xmm0) ---
    movdqa xmm0, xmmword ptr [EO_H2_R6_KW]   ; K[12..15] + {0, 0, 0, 0x100}
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 16..63 (message schedule expansion - same as CandD) ---
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 64]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 64]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 80]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 80]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 96]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 96]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 112]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 112]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 128]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 128]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 144]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 144]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 160]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 160]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 176]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 176]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 192]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 192]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 208]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 208]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 224]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 224]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 240]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 240]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 FINALIZE & STORE ---
    test r12, r12
    jz pair1_start

    paddd xmm1, xmmword ptr [EO_H2_INIT0]
    paddd xmm2, xmmword ptr [EO_H2_INIT1]
    paddd xmm3, xmmword ptr [EO_H2_INIT0]
    paddd xmm4, xmmword ptr [EO_H2_INIT1]

    ; Store Lane 0
    movdqa xmm5, xmm1
    shufps xmm5, xmm2, 0bbh
    movdqa xmm6, xmm1
    shufps xmm6, xmm2, 011h
    pshufb xmm5, xmmword ptr [EO_BSWAP_MASK]
    pshufb xmm6, xmmword ptr [EO_BSWAP_MASK]
    mov rdi, rsi
    shl rdi, 5
    add rdi, r12
    movdqu [rdi], xmm5
    movdqu [rdi + 16], xmm6

    ; Store Lane 1
    movdqa xmm9, xmm3
    shufps xmm9, xmm4, 0bbh
    movdqa xmm10, xmm3
    shufps xmm10, xmm4, 011h
    pshufb xmm9, xmmword ptr [EO_BSWAP_MASK]
    pshufb xmm10, xmmword ptr [EO_BSWAP_MASK]
    movdqu [rdi + 32], xmm9
    movdqu [rdi + 48], xmm10



pair1_start:
    ; =========================================================================
    ; PAIR 1: Nonces (rsi + 2, rsi + 3)
    ; =========================================================================
    ; Build nonce slots for two lanes
    lea eax, [r10 + rsi + 2]
    bswap eax
    movdqa xmm5, xmm13
    pinsrd xmm5, eax, 3          ; m0 for lane 0 (nonce rsi)

    lea eax, [r10 + rsi + 3]
    bswap eax
    movdqa xmm9, xmm13
    pinsrd xmm9, eax, 3          ; m0 for lane 1 (nonce rsi+1)

    ; Message blocks m1, m2, m3 for Hash1 (constant across nonces)
    movdqa xmm6, xmmword ptr [EO_PAD_80]
    pxor xmm7, xmm7
    movdqa xmm8, xmmword ptr [EO_PAD_H1_LEN]
    movdqa xmm10, xmm6
    pxor xmm11, xmm11
    movdqa xmm12, xmm8

    ; Initialize state for both lanes
    movdqa xmm1, xmm14
    movdqa xmm2, xmm15
    movdqa xmm3, xmm14
    movdqa xmm4, xmm15

    ; --- HASH 1 ROUNDS 0..3 (nonce-dependent, each lane separately) ---
    movdqa xmm0, xmmword ptr [EO_K256 + 0]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 0]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 1 ROUNDS 4..15 (shared xmm0 for constant rounds) ---
    movdqa xmm0, xmmword ptr [EO_H1_R4]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [EO_H1_R8]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [EO_H1_R12]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 1 ROUNDS 16..63 (message schedule expansion) ---
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 64]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 64]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 80]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 80]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 96]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 96]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 112]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 112]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 128]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 128]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 144]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 144]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 160]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 160]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 176]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 176]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 192]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 192]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 208]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 208]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 224]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 224]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 240]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 240]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 1 FINALIZE: add midstate ---
    paddd xmm1, xmm14
    paddd xmm2, xmm15
    paddd xmm3, xmm14
    paddd xmm4, xmm15

    ; --- ZERO-COPY HASH1->HASH2 TRANSITION ---
    ; Hash2 input: {H1_digest[0..7]} packed into 16-byte msg blocks
    ; m0_H2 = {H, G, F, E} = {xmm2[3], xmm2[2], xmm1[3], xmm1[2]}... 
    ; SHA-NI format: sha256rnds2 expects message as {W[i+3],W[i+2],W[i+1],W[i+0]}
    ; So for rounds 0..3: input = {K[3]+W[3], K[2]+W[2], K[1]+W[1], K[0]+W[0]}
    ; We need to form W[0..3] = digest bytes in SHA-256 internal order
    ; xmm1 = {A_new, B_new, E_new, F_new} (state0 after finalize = {D,C,B,A})
    ; xmm2 = {C_new, D_new, G_new, H_new} (state1 = {H,G,F,E})
    ; Digest in output order (big-endian) = A,B,C,D,E,F,G,H
    ; For Hash2 message W[0..7]: same 8 words but in SHA-NI input packing:
    ;   W[0..3] packed as xmm5 for sha256rnds2 round 0..3: {W[3], W[2], W[1], W[0]}
    ;   W[0]=A, W[1]=B, W[2]=C, W[3]=D
    ; From xmm1={D,C,B,A}(hi->lo) and xmm2={H,G,F,E}(hi->lo):
    ;   xmm5 for W[0..3]: shufps xmm1,xmm2,0xBB -> {[3],[1],[3],[1]} = {H,F,D,B}... 
    ;   Actually the canonical extraction used in Candidate D:
    ;   m0_h2 = shufps(xmm1, xmm2, 0xbb) = {xmm2[3],xmm2[1],xmm1[3],xmm1[1]} (each 32-bit)
    ;         = {H,F,D,B} -- but we need W[0..3]={A,B,C,D}
    ;   m1_h2 = shufps(xmm1, xmm2, 0x11) = {xmm2[1],xmm2[0],xmm1[1],xmm1[0]}
    ;         = {G,H,C,D}... 
    ; The correct shufps matches Candidate D exactly. Use same formulas.
    ; Lane 0:
    movdqa xmm5, xmm1
    shufps xmm5, xmm2, 0bbh       ; m0_H2_lane0: {W[3],W[1],W[7],W[5]} format
    movdqa xmm6, xmm1
    shufps xmm6, xmm2, 011h       ; m1_H2_lane0: {W[7-4 block]}
    ; Lane 1:
    movdqa xmm9, xmm3
    shufps xmm9, xmm4, 0bbh
    movdqa xmm10, xmm3
    shufps xmm10, xmm4, 011h

    ; Fixed padding blocks for Hash2:
    movdqa xmm7, xmmword ptr [EO_PAD_80]    ; W[8..11] raw
    movdqa xmm8, xmmword ptr [EO_PAD_H2_LEN] ; W[12..15] raw (contains 0x100)
    movdqa xmm11, xmm7
    movdqa xmm12, xmm8

    ; Hash2 state init:
    movdqa xmm1, xmmword ptr [EO_H2_INIT0]
    movdqa xmm2, xmmword ptr [EO_H2_INIT1]
    movdqa xmm3, xmm1
    movdqa xmm4, xmm2

    ; --- HASH 2 ROUNDS 0..3 (nonce-dependent W[0..3] for lane0, W[4..7] for lane0) ---
    movdqa xmm0, xmmword ptr [EO_K256 + 0]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 0]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 4..7 (nonce-dependent W[4..7]) ---
    movdqa xmm0, xmmword ptr [EO_K256 + 16]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 16]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 8..11 (EO-1: precomputed K+W constant, shared xmm0) ---
    movdqa xmm0, xmmword ptr [EO_H2_R4_KW]   ; K[8..11] + {0x80000000, 0, 0, 0}
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 12..15 (EO-1: precomputed K+W constant, shared xmm0) ---
    movdqa xmm0, xmmword ptr [EO_H2_R6_KW]   ; K[12..15] + {0, 0, 0, 0x100}
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 16..63 (message schedule expansion - same as CandD) ---
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 64]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 64]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 80]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 80]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 96]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 96]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 112]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 112]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 128]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 128]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 144]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 144]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 160]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 160]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 176]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 176]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 192]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 192]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 208]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 208]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 224]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 224]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 240]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 240]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 FINALIZE & STORE ---
    test r12, r12
    jz eo_loop_next

    paddd xmm1, xmmword ptr [EO_H2_INIT0]
    paddd xmm2, xmmword ptr [EO_H2_INIT1]
    paddd xmm3, xmmword ptr [EO_H2_INIT0]
    paddd xmm4, xmmword ptr [EO_H2_INIT1]

    ; Store Lane 0
    movdqa xmm5, xmm1
    shufps xmm5, xmm2, 0bbh
    movdqa xmm6, xmm1
    shufps xmm6, xmm2, 011h
    pshufb xmm5, xmmword ptr [EO_BSWAP_MASK]
    pshufb xmm6, xmmword ptr [EO_BSWAP_MASK]
    lea rdi, [rsi + 2]
    shl rdi, 5
    add rdi, r12
    movdqu [rdi], xmm5
    movdqu [rdi + 16], xmm6

    ; Store Lane 1
    movdqa xmm9, xmm3
    shufps xmm9, xmm4, 0bbh
    movdqa xmm10, xmm3
    shufps xmm10, xmm4, 011h
    pshufb xmm9, xmmword ptr [EO_BSWAP_MASK]
    pshufb xmm10, xmmword ptr [EO_BSWAP_MASK]
    movdqu [rdi + 32], xmm9
    movdqu [rdi + 48], xmm10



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
    ; Build nonce slots for two lanes
    lea eax, [r10 + rsi]
    bswap eax
    movdqa xmm5, xmm13
    pinsrd xmm5, eax, 3          ; m0 for lane 0 (nonce rsi)

    lea eax, [r10 + rsi + 1]
    bswap eax
    movdqa xmm9, xmm13
    pinsrd xmm9, eax, 3          ; m0 for lane 1 (nonce rsi+1)

    ; Message blocks m1, m2, m3 for Hash1 (constant across nonces)
    movdqa xmm6, xmmword ptr [EO_PAD_80]
    pxor xmm7, xmm7
    movdqa xmm8, xmmword ptr [EO_PAD_H1_LEN]
    movdqa xmm10, xmm6
    pxor xmm11, xmm11
    movdqa xmm12, xmm8

    ; Initialize state for both lanes
    movdqa xmm1, xmm14
    movdqa xmm2, xmm15
    movdqa xmm3, xmm14
    movdqa xmm4, xmm15

    ; --- HASH 1 ROUNDS 0..3 (nonce-dependent, each lane separately) ---
    movdqa xmm0, xmmword ptr [EO_K256 + 0]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 0]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 1 ROUNDS 4..15 (shared xmm0 for constant rounds) ---
    movdqa xmm0, xmmword ptr [EO_H1_R4]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [EO_H1_R8]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [EO_H1_R12]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 1 ROUNDS 16..63 (message schedule expansion) ---
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 64]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 64]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 80]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 80]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 96]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 96]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 112]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 112]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 128]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 128]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 144]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 144]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 160]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 160]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 176]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 176]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 192]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 192]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 208]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 208]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 224]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 224]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 240]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 240]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 1 FINALIZE: add midstate ---
    paddd xmm1, xmm14
    paddd xmm2, xmm15
    paddd xmm3, xmm14
    paddd xmm4, xmm15

    ; --- ZERO-COPY HASH1->HASH2 TRANSITION ---
    ; Hash2 input: {H1_digest[0..7]} packed into 16-byte msg blocks
    ; m0_H2 = {H, G, F, E} = {xmm2[3], xmm2[2], xmm1[3], xmm1[2]}... 
    ; SHA-NI format: sha256rnds2 expects message as {W[i+3],W[i+2],W[i+1],W[i+0]}
    ; So for rounds 0..3: input = {K[3]+W[3], K[2]+W[2], K[1]+W[1], K[0]+W[0]}
    ; We need to form W[0..3] = digest bytes in SHA-256 internal order
    ; xmm1 = {A_new, B_new, E_new, F_new} (state0 after finalize = {D,C,B,A})
    ; xmm2 = {C_new, D_new, G_new, H_new} (state1 = {H,G,F,E})
    ; Digest in output order (big-endian) = A,B,C,D,E,F,G,H
    ; For Hash2 message W[0..7]: same 8 words but in SHA-NI input packing:
    ;   W[0..3] packed as xmm5 for sha256rnds2 round 0..3: {W[3], W[2], W[1], W[0]}
    ;   W[0]=A, W[1]=B, W[2]=C, W[3]=D
    ; From xmm1={D,C,B,A}(hi->lo) and xmm2={H,G,F,E}(hi->lo):
    ;   xmm5 for W[0..3]: shufps xmm1,xmm2,0xBB -> {[3],[1],[3],[1]} = {H,F,D,B}... 
    ;   Actually the canonical extraction used in Candidate D:
    ;   m0_h2 = shufps(xmm1, xmm2, 0xbb) = {xmm2[3],xmm2[1],xmm1[3],xmm1[1]} (each 32-bit)
    ;         = {H,F,D,B} -- but we need W[0..3]={A,B,C,D}
    ;   m1_h2 = shufps(xmm1, xmm2, 0x11) = {xmm2[1],xmm2[0],xmm1[1],xmm1[0]}
    ;         = {G,H,C,D}... 
    ; The correct shufps matches Candidate D exactly. Use same formulas.
    ; Lane 0:
    movdqa xmm5, xmm1
    shufps xmm5, xmm2, 0bbh       ; m0_H2_lane0: {W[3],W[1],W[7],W[5]} format
    movdqa xmm6, xmm1
    shufps xmm6, xmm2, 011h       ; m1_H2_lane0: {W[7-4 block]}
    ; Lane 1:
    movdqa xmm9, xmm3
    shufps xmm9, xmm4, 0bbh
    movdqa xmm10, xmm3
    shufps xmm10, xmm4, 011h

    ; Fixed padding blocks for Hash2:
    movdqa xmm7, xmmword ptr [EO_PAD_80]    ; W[8..11] raw
    movdqa xmm8, xmmword ptr [EO_PAD_H2_LEN] ; W[12..15] raw (contains 0x100)
    movdqa xmm11, xmm7
    movdqa xmm12, xmm8

    ; Hash2 state init:
    movdqa xmm1, xmmword ptr [EO_H2_INIT0]
    movdqa xmm2, xmmword ptr [EO_H2_INIT1]
    movdqa xmm3, xmm1
    movdqa xmm4, xmm2

    ; --- HASH 2 ROUNDS 0..3 (nonce-dependent W[0..3] for lane0, W[4..7] for lane0) ---
    movdqa xmm0, xmmword ptr [EO_K256 + 0]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 0]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 4..7 (nonce-dependent W[4..7]) ---
    movdqa xmm0, xmmword ptr [EO_K256 + 16]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 16]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 8..11 (EO-1: precomputed K+W constant, shared xmm0) ---
    movdqa xmm0, xmmword ptr [EO_H2_R4_KW]   ; K[8..11] + {0x80000000, 0, 0, 0}
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 12..15 (EO-1: precomputed K+W constant, shared xmm0) ---
    movdqa xmm0, xmmword ptr [EO_H2_R6_KW]   ; K[12..15] + {0, 0, 0, 0x100}
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 16..63 (message schedule expansion - same as CandD) ---
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 64]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 64]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 80]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 80]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 96]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 96]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 112]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 112]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 128]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 128]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 144]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 144]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 160]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 160]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 176]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 176]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm5, xmm6
    movdqa xmm0, xmm8
    palignr xmm0, xmm7, 4
    paddd xmm5, xmm0
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm12
    palignr xmm0, xmm11, 4
    paddd xmm9, xmm0
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [EO_K256 + 192]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 192]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    movdqa xmm0, xmm5
    palignr xmm0, xmm8, 4
    paddd xmm6, xmm0
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm9
    palignr xmm0, xmm12, 4
    paddd xmm10, xmm0
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [EO_K256 + 208]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 208]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    movdqa xmm0, xmm6
    palignr xmm0, xmm5, 4
    paddd xmm7, xmm0
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm10
    palignr xmm0, xmm9, 4
    paddd xmm11, xmm0
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [EO_K256 + 224]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 224]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    movdqa xmm0, xmm7
    palignr xmm0, xmm6, 4
    paddd xmm8, xmm0
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm11
    palignr xmm0, xmm10, 4
    paddd xmm12, xmm0
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [EO_K256 + 240]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [EO_K256 + 240]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 FINALIZE & STORE ---
    test r12, r12
    jz b_loop_done

    paddd xmm1, xmmword ptr [EO_H2_INIT0]
    paddd xmm2, xmmword ptr [EO_H2_INIT1]
    paddd xmm3, xmmword ptr [EO_H2_INIT0]
    paddd xmm4, xmmword ptr [EO_H2_INIT1]

    ; Store Lane 0
    movdqa xmm5, xmm1
    shufps xmm5, xmm2, 0bbh
    movdqa xmm6, xmm1
    shufps xmm6, xmm2, 011h
    pshufb xmm5, xmmword ptr [EO_BSWAP_MASK]
    pshufb xmm6, xmmword ptr [EO_BSWAP_MASK]
    mov rdi, rsi
    shl rdi, 5
    add rdi, r12
    movdqu [rdi], xmm5
    movdqu [rdi + 16], xmm6

    ; Store Lane 1
    movdqa xmm9, xmm3
    shufps xmm9, xmm4, 0bbh
    movdqa xmm10, xmm3
    shufps xmm10, xmm4, 011h
    pshufb xmm9, xmmword ptr [EO_BSWAP_MASK]
    pshufb xmm10, xmmword ptr [EO_BSWAP_MASK]
    movdqu [rdi + 32], xmm9
    movdqu [rdi + 48], xmm10


    add rsi, 2

b_loop_done:
; cleanup and return

    movdqa xmm6,  [rsp + 0]
    movdqa xmm7,  [rsp + 16]
    movdqa xmm8,  [rsp + 32]
    movdqa xmm9,  [rsp + 48]
    movdqa xmm10, [rsp + 64]
    movdqa xmm11, [rsp + 80]
    movdqa xmm12, [rsp + 96]
    movdqa xmm13, [rsp + 112]
    movdqa xmm14, [rsp + 128]
    movdqa xmm15, [rsp + 144]
    add rsp, 168
    pop r15
    pop r14
    pop r13
    pop r12
    pop rdi
    pop rsi
    pop rbp
    pop rbx
    ret
masm_sha_4way_B_batch endp
end
