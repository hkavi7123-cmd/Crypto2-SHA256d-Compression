; PURE ZERO-SPILL 2-WAY INTERLEAVED LATENCY-HIDDEN SHA-NI KERNEL
; Dual-lane double-pumped execution eliminating pipeline stalls
; Intel Gracemont / Golden Cove architecture
.code

.data
align 16
K256_TABLE label dword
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
C_PAD_80 dd 080000000h, 0, 0, 0
C_PAD_H1_LEN dd 0, 0, 0, 000000280h
C_PAD_H2_LEN dd 0, 0, 0, 000000100h
H256_INIT0 dd 09b05688ch, 0510e527fh, 0bb67ae85h, 06a09e667h
H256_INIT1 dd 05be0cd19h, 01f83d9abh, 0a54ff53ah, 03c6ef372h
BSWAP_MASK db 3, 2, 1, 0, 7, 6, 5, 4, 11, 10, 9, 8, 15, 14, 13, 12

.code
public masm_shani_interleaved_2way_batch

masm_shani_interleaved_2way_batch proc frame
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
    sub rsp, 200
    .allocstack 200
    movdqa [rsp + 0], xmm6
    .savexmm128 xmm6, 0
    movdqa [rsp + 16], xmm7
    .savexmm128 xmm7, 16
    movdqa [rsp + 32], xmm8
    .savexmm128 xmm8, 32
    movdqa [rsp + 48], xmm9
    .savexmm128 xmm9, 48
    movdqa [rsp + 64], xmm10
    .savexmm128 xmm10, 64
    movdqa [rsp + 80], xmm11
    .savexmm128 xmm11, 80
    movdqa [rsp + 96], xmm12
    .savexmm128 xmm12, 96
    movdqa [rsp + 112], xmm13
    .savexmm128 xmm13, 112
    movdqa [rsp + 128], xmm14
    .savexmm128 xmm14, 128
    movdqa [rsp + 144], xmm15
    .savexmm128 xmm15, 144
    .endprolog

    mov r10d, dword ptr [rsp + 264 + 40]  ; start_nonce
    mov r11d, dword ptr [rsp + 264 + 48]  ; count
    mov r12, qword ptr [rsp + 264 + 56]   ; out_digests

    ; Precompute midstate into stack slots [rsp + 160] (mid0) and [rsp + 176] (mid1)
    mov eax, dword ptr [rcx + 20] ; mid[5]
    pinsrd xmm0, eax, 0
    mov eax, dword ptr [rcx + 16] ; mid[4]
    pinsrd xmm0, eax, 1
    mov eax, dword ptr [rcx + 4]  ; mid[1]
    pinsrd xmm0, eax, 2
    mov eax, dword ptr [rcx + 0]  ; mid[0]
    pinsrd xmm0, eax, 3
    movdqa [rsp + 160], xmm0      ; mid0

    mov eax, dword ptr [rcx + 28] ; mid[7]
    pinsrd xmm0, eax, 0
    mov eax, dword ptr [rcx + 24] ; mid[6]
    pinsrd xmm0, eax, 1
    mov eax, dword ptr [rcx + 12] ; mid[3]
    pinsrd xmm0, eax, 2
    mov eax, dword ptr [rcx + 8]  ; mid[2]
    pinsrd xmm0, eax, 3
    movdqa [rsp + 176], xmm0      ; mid1

    ; Base message block: W0, W1, W2
    pxor xmm0, xmm0
    pinsrd xmm0, edx, 0
    pinsrd xmm0, r8d, 1
    pinsrd xmm0, r9d, 2
    movdqa [rsp + 192], xmm0      ; m0_base

    xor rsi, rsi                 ; loop index i = 0
    cmp r11d, 2
    jb loop_done
    mov rbx, r11
    dec rbx

align 16
loop_start:
    ; Compute n0 and n1 into m0_0 (xmm5) and m0_1 (xmm9)
    lea eax, [r10 + rsi]
    bswap eax
    movdqa xmm5, [rsp + 192]
    pinsrd xmm5, eax, 3          ; m0_0

    lea eax, [r10 + rsi + 1]
    bswap eax
    movdqa xmm9, [rsp + 192]
    pinsrd xmm9, eax, 3          ; m0_1

    ; m1, m2, m3 constants
    movdqa xmm6, xmmword ptr [C_PAD_80]
    pxor xmm7, xmm7
    movdqa xmm8, xmmword ptr [C_PAD_H1_LEN]
    movdqa xmm10, xmm6
    pxor xmm11, xmm11
    movdqa xmm12, xmm8

    ; State init: s0_0=xmm1, s1_0=xmm2, s0_1=xmm3, s1_1=xmm4
    movdqa xmm1, [rsp + 160]      ; mid0
    movdqa xmm2, [rsp + 176]      ; mid1
    movdqa xmm3, xmm1
    movdqa xmm4, xmm2

    ; --- HASH 1 ROUNDS 0..15 (INTERLEAVED) ---
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 32]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 32]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 48]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 48]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    ; --- HASH 1 ROUNDS 16..31 (INTERLEAVED) ---
    sha256msg1 xmm5, xmm6
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm8
    movdqa xmm13, xmm12
    palignr xmm0, xmm7, 4
    palignr xmm13, xmm11, 4
    paddd xmm5, xmm0
    paddd xmm9, xmm13
    sha256msg2 xmm5, xmm8
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm5
    movdqa xmm13, xmm9
    palignr xmm0, xmm8, 4
    palignr xmm13, xmm12, 4
    paddd xmm6, xmm0
    paddd xmm10, xmm13
    sha256msg2 xmm6, xmm5
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm6
    movdqa xmm13, xmm10
    palignr xmm0, xmm5, 4
    palignr xmm13, xmm9, 4
    paddd xmm7, xmm0
    paddd xmm11, xmm13
    sha256msg2 xmm7, xmm6
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm7
    movdqa xmm13, xmm11
    palignr xmm0, xmm6, 4
    palignr xmm13, xmm10, 4
    paddd xmm8, xmm0
    paddd xmm12, xmm13
    sha256msg2 xmm8, xmm7
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    ; --- HASH 1 ROUNDS 32..47 (INTERLEAVED) ---
    sha256msg1 xmm5, xmm6
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm8
    movdqa xmm13, xmm12
    palignr xmm0, xmm7, 4
    palignr xmm13, xmm11, 4
    paddd xmm5, xmm0
    paddd xmm9, xmm13
    sha256msg2 xmm5, xmm8
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm5
    movdqa xmm13, xmm9
    palignr xmm0, xmm8, 4
    palignr xmm13, xmm12, 4
    paddd xmm6, xmm0
    paddd xmm10, xmm13
    sha256msg2 xmm6, xmm5
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm6
    movdqa xmm13, xmm10
    palignr xmm0, xmm5, 4
    palignr xmm13, xmm9, 4
    paddd xmm7, xmm0
    paddd xmm11, xmm13
    sha256msg2 xmm7, xmm6
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm7
    movdqa xmm13, xmm11
    palignr xmm0, xmm6, 4
    palignr xmm13, xmm10, 4
    paddd xmm8, xmm0
    paddd xmm12, xmm13
    sha256msg2 xmm8, xmm7
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    ; --- HASH 1 ROUNDS 48..63 (INTERLEAVED) ---
    sha256msg1 xmm5, xmm6
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm8
    movdqa xmm13, xmm12
    palignr xmm0, xmm7, 4
    palignr xmm13, xmm11, 4
    paddd xmm5, xmm0
    paddd xmm9, xmm13
    sha256msg2 xmm5, xmm8
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm5
    movdqa xmm13, xmm9
    palignr xmm0, xmm8, 4
    palignr xmm13, xmm12, 4
    paddd xmm6, xmm0
    paddd xmm10, xmm13
    sha256msg2 xmm6, xmm5
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm6
    movdqa xmm13, xmm10
    palignr xmm0, xmm5, 4
    palignr xmm13, xmm9, 4
    paddd xmm7, xmm0
    paddd xmm11, xmm13
    sha256msg2 xmm7, xmm6
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm7
    movdqa xmm13, xmm11
    palignr xmm0, xmm6, 4
    palignr xmm13, xmm10, 4
    paddd xmm8, xmm0
    paddd xmm12, xmm13
    sha256msg2 xmm8, xmm7
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    ; --- HASH 1 FINALIZE & ZERO-COPY FUNCTION STITCHING TO HASH 2 ---
    paddd xmm1, [rsp + 160]      ; out0_0 = s0_0 + mid0
    paddd xmm2, [rsp + 176]      ; out1_0 = s1_0 + mid1
    paddd xmm3, [rsp + 160]      ; out0_1 = s0_1 + mid0
    paddd xmm4, [rsp + 176]      ; out1_1 = s1_1 + mid1

    ; Form Hash 2 message schedule in-register:
    movdqa xmm5, xmm1
    shufps xmm5, xmm2, 0bbh      ; m0_0
    movdqa xmm6, xmm1
    shufps xmm6, xmm2, 011h      ; m1_0
    movdqa xmm7, xmmword ptr [C_PAD_80]
    movdqa xmm8, xmmword ptr [C_PAD_H2_LEN]

    movdqa xmm9, xmm3
    shufps xmm9, xmm4, 0bbh      ; m0_1
    movdqa xmm10, xmm3
    shufps xmm10, xmm4, 011h     ; m1_1
    movdqa xmm11, xmm7
    movdqa xmm12, xmm8

    ; Hash 2 state init: H256_INIT0 and H256_INIT1
    movdqa xmm1, xmmword ptr [H256_INIT0]
    movdqa xmm2, xmmword ptr [H256_INIT1]
    movdqa xmm3, xmm1
    movdqa xmm4, xmm2

    ; --- HASH 2 ROUNDS 0..15 (INTERLEAVED) ---
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 32]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 32]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 48]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 48]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    ; --- HASH 2 ROUNDS 16..31 (INTERLEAVED) ---
    sha256msg1 xmm5, xmm6
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm8
    movdqa xmm13, xmm12
    palignr xmm0, xmm7, 4
    palignr xmm13, xmm11, 4
    paddd xmm5, xmm0
    paddd xmm9, xmm13
    sha256msg2 xmm5, xmm8
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm5
    movdqa xmm13, xmm9
    palignr xmm0, xmm8, 4
    palignr xmm13, xmm12, 4
    paddd xmm6, xmm0
    paddd xmm10, xmm13
    sha256msg2 xmm6, xmm5
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm6
    movdqa xmm13, xmm10
    palignr xmm0, xmm5, 4
    palignr xmm13, xmm9, 4
    paddd xmm7, xmm0
    paddd xmm11, xmm13
    sha256msg2 xmm7, xmm6
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm7
    movdqa xmm13, xmm11
    palignr xmm0, xmm6, 4
    palignr xmm13, xmm10, 4
    paddd xmm8, xmm0
    paddd xmm12, xmm13
    sha256msg2 xmm8, xmm7
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    ; --- HASH 2 ROUNDS 32..47 (INTERLEAVED) ---
    sha256msg1 xmm5, xmm6
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm8
    movdqa xmm13, xmm12
    palignr xmm0, xmm7, 4
    palignr xmm13, xmm11, 4
    paddd xmm5, xmm0
    paddd xmm9, xmm13
    sha256msg2 xmm5, xmm8
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm5
    movdqa xmm13, xmm9
    palignr xmm0, xmm8, 4
    palignr xmm13, xmm12, 4
    paddd xmm6, xmm0
    paddd xmm10, xmm13
    sha256msg2 xmm6, xmm5
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm6
    movdqa xmm13, xmm10
    palignr xmm0, xmm5, 4
    palignr xmm13, xmm9, 4
    paddd xmm7, xmm0
    paddd xmm11, xmm13
    sha256msg2 xmm7, xmm6
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm7
    movdqa xmm13, xmm11
    palignr xmm0, xmm6, 4
    palignr xmm13, xmm10, 4
    paddd xmm8, xmm0
    paddd xmm12, xmm13
    sha256msg2 xmm8, xmm7
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    ; --- HASH 2 ROUNDS 48..63 (INTERLEAVED) ---
    sha256msg1 xmm5, xmm6
    sha256msg1 xmm9, xmm10
    movdqa xmm0, xmm8
    movdqa xmm13, xmm12
    palignr xmm0, xmm7, 4
    palignr xmm13, xmm11, 4
    paddd xmm5, xmm0
    paddd xmm9, xmm13
    sha256msg2 xmm5, xmm8
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm6, xmm7
    sha256msg1 xmm10, xmm11
    movdqa xmm0, xmm5
    movdqa xmm13, xmm9
    palignr xmm0, xmm8, 4
    palignr xmm13, xmm12, 4
    paddd xmm6, xmm0
    paddd xmm10, xmm13
    sha256msg2 xmm6, xmm5
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm7, xmm8
    sha256msg1 xmm11, xmm12
    movdqa xmm0, xmm6
    movdqa xmm13, xmm10
    palignr xmm0, xmm5, 4
    palignr xmm13, xmm9, 4
    paddd xmm7, xmm0
    paddd xmm11, xmm13
    sha256msg2 xmm7, xmm6
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    sha256msg1 xmm8, xmm5
    sha256msg1 xmm12, xmm9
    movdqa xmm0, xmm7
    movdqa xmm13, xmm11
    palignr xmm0, xmm6, 4
    palignr xmm13, xmm10, 4
    paddd xmm8, xmm0
    paddd xmm12, xmm13
    sha256msg2 xmm8, xmm7
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm14, xmm0, 0Eh
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm15, xmm0, 0Eh
    movdqa xmm0, xmm14
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmm15
    sha256rnds2 xmm3, xmm4, xmm0
    ; --- HASH 2 FINALIZE & OUTPUT HANDLING ---
    paddd xmm1, xmmword ptr [H256_INIT0]
    paddd xmm2, xmmword ptr [H256_INIT1]
    paddd xmm3, xmmword ptr [H256_INIT0]
    paddd xmm4, xmmword ptr [H256_INIT1]

    ; If out_digests != NULL, store 32-byte canonical digests
    test r12, r12
    jz loop_next

    ; Store Lane 0 (32 bytes)
    ; out0 = {D, C, B, A}, out1 = {H, G, F, E}
    movdqa xmm5, xmm1
    shufps xmm5, xmm2, 0bbh      ; {h[0], h[1], h[2], h[3]}
    movdqa xmm6, xmm1
    shufps xmm6, xmm2, 011h      ; {h[4], h[5], h[6], h[7]}
    pshufb xmm5, xmmword ptr [BSWAP_MASK]
    pshufb xmm6, xmmword ptr [BSWAP_MASK]
    mov rdi, rsi
    shl rdi, 5                   ; 32 * i
    add rdi, r12
    movdqu [rdi], xmm5
    movdqu [rdi + 16], xmm6

    ; Store Lane 1 (32 bytes)
    movdqa xmm9, xmm3
    shufps xmm9, xmm4, 0bbh      ; {h[0], h[1], h[2], h[3]}
    movdqa xmm10, xmm3
    shufps xmm10, xmm4, 011h     ; {h[4], h[5], h[6], h[7]}
    pshufb xmm9, xmmword ptr [BSWAP_MASK]
    pshufb xmm10, xmmword ptr [BSWAP_MASK]
    movdqu [rdi + 32], xmm9
    movdqu [rdi + 48], xmm10

loop_next:
    add rsi, 2
    cmp rsi, rbx
    jbe loop_start

loop_done:
    ; Epilogue: restore callee-saved registers
    movdqa xmm6, [rsp + 0]
    movdqa xmm7, [rsp + 16]
    movdqa xmm8, [rsp + 32]
    movdqa xmm9, [rsp + 48]
    movdqa xmm10, [rsp + 64]
    movdqa xmm11, [rsp + 80]
    movdqa xmm12, [rsp + 96]
    movdqa xmm13, [rsp + 112]
    movdqa xmm14, [rsp + 128]
    movdqa xmm15, [rsp + 144]
    add rsp, 200
    pop r15
    pop r14
    pop r13
    pop r12
    pop rdi
    pop rsi
    pop rbp
    pop rbx
    ret
masm_shani_interleaved_2way_batch endp
end