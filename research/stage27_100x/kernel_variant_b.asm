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
PAD_80     dd 080000000h, 0, 0, 0
PAD_H1_LEN dd 0, 0, 0, 000000280h
PAD_H2_LEN dd 0, 0, 0, 000000100h
H2_INIT0   dd 09b05688ch, 0510e527fh, 0bb67ae85h, 06a09e667h
H2_INIT1   dd 05be0cd19h, 01f83d9abh, 0a54ff53ah, 03c6ef372h
H1_R4      dd 0b956c25bh, 059f111f1h, 0923f82a4h, 0ab1c5ed5h
H1_R8      dd 0d807aa98h, 012835b01h, 0243185beh, 0550c7dc3h
H1_R12     dd 072be5d74h, 080deb1feh, 09bdc06a7h, 0c19bf3f4h
H2_R4_KW   dd 05807aa98h, 012835b01h, 0243185beh, 0550c7dc3h
H2_R6_KW   dd 072be5d74h, 080deb1feh, 09bdc06a7h, 0c19bf274h
BSWAP_MASK db 3, 2, 1, 0, 7, 6, 5, 4, 11, 10, 9, 8, 15, 14, 13, 12

.code
public masm_variant_b_batch
masm_variant_b_batch proc frame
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
    sub rsp, 184
    .allocstack 184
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

    mov r10d, dword ptr [rsp + 248 + 40]   ; start_nonce
    mov r11d, dword ptr [rsp + 248 + 48]   ; count
    mov r12,  qword ptr [rsp + 248 + 56]   ; out_digests

    ; Load midstate into xmm14 and xmm15
    mov eax, dword ptr [rcx + 20]
    pinsrd xmm14, eax, 0
    mov eax, dword ptr [rcx + 16]
    pinsrd xmm14, eax, 1
    mov eax, dword ptr [rcx + 4]
    pinsrd xmm14, eax, 2
    mov eax, dword ptr [rcx + 0]
    pinsrd xmm14, eax, 3

    mov eax, dword ptr [rcx + 28]
    pinsrd xmm15, eax, 0
    mov eax, dword ptr [rcx + 24]
    pinsrd xmm15, eax, 1
    mov eax, dword ptr [rcx + 12]
    pinsrd xmm15, eax, 2
    mov eax, dword ptr [rcx + 8]
    pinsrd xmm15, eax, 3

    ; Store base W0..W2 into stack slot [rsp + 160] to free xmm13 for pipelined scratch
    pxor xmm0, xmm0
    pinsrd xmm0, edx, 0
    pinsrd xmm0, r8d, 1
    pinsrd xmm0, r9d, 2
    movdqa [rsp + 160], xmm0

    xor rsi, rsi
    cmp r11d, 2
    jb vb_loop_done
    mov rbx, r11
    dec rbx

align 16
vb_loop_start:
    lea eax, [r10 + rsi]
    bswap eax
    movdqa xmm5, [rsp + 160]
    pinsrd xmm5, eax, 3

    lea eax, [r10 + rsi + 1]
    bswap eax
    movdqa xmm9, [rsp + 160]
    pinsrd xmm9, eax, 3

    movdqa xmm6, xmmword ptr [PAD_80]
    pxor xmm7, xmm7
    movdqa xmm8, xmmword ptr [PAD_H1_LEN]
    movdqa xmm10, xmm6
    pxor xmm11, xmm11
    movdqa xmm12, xmm8

    movdqa xmm1, xmm14
    movdqa xmm2, xmm15
    movdqa xmm3, xmm14
    movdqa xmm4, xmm15

    ; --- HASH 1 ROUNDS 0..3 ---
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0

    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 1 ROUNDS 4..15 (shared constants) ---
    movdqa xmm0, xmmword ptr [H1_R4]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    movdqa xmm0, xmmword ptr [H1_R8]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    movdqa xmm0, xmmword ptr [H1_R12]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    ; HASH 1 Rounds 16..19
    sha256msg1 xmm5, xmm6
    movdqa xmm13, xmm8
    palignr xmm13, xmm7, 4
    paddd xmm5, xmm13
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm13, xmm12
    palignr xmm13, xmm11, 4
    paddd xmm9, xmm13
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 1 Rounds 20..23
    sha256msg1 xmm6, xmm7
    movdqa xmm13, xmm5
    palignr xmm13, xmm8, 4
    paddd xmm6, xmm13
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm13, xmm9
    palignr xmm13, xmm12, 4
    paddd xmm10, xmm13
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 1 Rounds 24..27
    sha256msg1 xmm7, xmm8
    movdqa xmm13, xmm6
    palignr xmm13, xmm5, 4
    paddd xmm7, xmm13
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm13, xmm10
    palignr xmm13, xmm9, 4
    paddd xmm11, xmm13
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 1 Rounds 28..31
    sha256msg1 xmm8, xmm5
    movdqa xmm13, xmm7
    palignr xmm13, xmm6, 4
    paddd xmm8, xmm13
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm13, xmm11
    palignr xmm13, xmm10, 4
    paddd xmm12, xmm13
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 1 Rounds 32..35
    sha256msg1 xmm5, xmm6
    movdqa xmm13, xmm8
    palignr xmm13, xmm7, 4
    paddd xmm5, xmm13
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm13, xmm12
    palignr xmm13, xmm11, 4
    paddd xmm9, xmm13
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 1 Rounds 36..39
    sha256msg1 xmm6, xmm7
    movdqa xmm13, xmm5
    palignr xmm13, xmm8, 4
    paddd xmm6, xmm13
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm13, xmm9
    palignr xmm13, xmm12, 4
    paddd xmm10, xmm13
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 1 Rounds 40..43
    sha256msg1 xmm7, xmm8
    movdqa xmm13, xmm6
    palignr xmm13, xmm5, 4
    paddd xmm7, xmm13
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm13, xmm10
    palignr xmm13, xmm9, 4
    paddd xmm11, xmm13
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 1 Rounds 44..47
    sha256msg1 xmm8, xmm5
    movdqa xmm13, xmm7
    palignr xmm13, xmm6, 4
    paddd xmm8, xmm13
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm13, xmm11
    palignr xmm13, xmm10, 4
    paddd xmm12, xmm13
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 1 Rounds 48..51
    sha256msg1 xmm5, xmm6
    movdqa xmm13, xmm8
    palignr xmm13, xmm7, 4
    paddd xmm5, xmm13
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm13, xmm12
    palignr xmm13, xmm11, 4
    paddd xmm9, xmm13
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 1 Rounds 52..55
    sha256msg1 xmm6, xmm7
    movdqa xmm13, xmm5
    palignr xmm13, xmm8, 4
    paddd xmm6, xmm13
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm13, xmm9
    palignr xmm13, xmm12, 4
    paddd xmm10, xmm13
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 1 Rounds 56..59
    sha256msg1 xmm7, xmm8
    movdqa xmm13, xmm6
    palignr xmm13, xmm5, 4
    paddd xmm7, xmm13
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm13, xmm10
    palignr xmm13, xmm9, 4
    paddd xmm11, xmm13
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 1 Rounds 60..63
    sha256msg1 xmm8, xmm5
    movdqa xmm13, xmm7
    palignr xmm13, xmm6, 4
    paddd xmm8, xmm13
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm13, xmm11
    palignr xmm13, xmm10, 4
    paddd xmm12, xmm13
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 1 FINALIZE & ZERO-COPY TRANSITION TO HASH 2 ---
    paddd xmm1, xmm14
    paddd xmm2, xmm15
    paddd xmm3, xmm14
    paddd xmm4, xmm15

    movdqa xmm5, xmm1
    shufps xmm5, xmm2, 0bbh
    movdqa xmm6, xmm1
    shufps xmm6, xmm2, 011h

    movdqa xmm9, xmm3
    shufps xmm9, xmm4, 0bbh
    movdqa xmm10, xmm3
    shufps xmm10, xmm4, 011h

    movdqa xmm7, xmmword ptr [PAD_80]
    movdqa xmm8, xmmword ptr [PAD_H2_LEN]
    movdqa xmm11, xmm7
    movdqa xmm12, xmm8

    movdqa xmm1, xmmword ptr [H2_INIT0]
    movdqa xmm2, xmmword ptr [H2_INIT1]
    movdqa xmm3, xmm1
    movdqa xmm4, xmm2

    ; --- HASH 2 ROUNDS 0..3 ---
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0

    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 4..7 ---
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0

    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 ROUNDS 8..15 (fused constants) ---
    movdqa xmm0, xmmword ptr [H2_R4_KW]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    movdqa xmm0, xmmword ptr [H2_R6_KW]
    sha256rnds2 xmm2, xmm1, xmm0
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    sha256rnds2 xmm3, xmm4, xmm0

    ; HASH 2 Rounds 16..19
    sha256msg1 xmm5, xmm6
    movdqa xmm13, xmm8
    palignr xmm13, xmm7, 4
    paddd xmm5, xmm13
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm13, xmm12
    palignr xmm13, xmm11, 4
    paddd xmm9, xmm13
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 2 Rounds 20..23
    sha256msg1 xmm6, xmm7
    movdqa xmm13, xmm5
    palignr xmm13, xmm8, 4
    paddd xmm6, xmm13
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm13, xmm9
    palignr xmm13, xmm12, 4
    paddd xmm10, xmm13
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 2 Rounds 24..27
    sha256msg1 xmm7, xmm8
    movdqa xmm13, xmm6
    palignr xmm13, xmm5, 4
    paddd xmm7, xmm13
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm13, xmm10
    palignr xmm13, xmm9, 4
    paddd xmm11, xmm13
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 2 Rounds 28..31
    sha256msg1 xmm8, xmm5
    movdqa xmm13, xmm7
    palignr xmm13, xmm6, 4
    paddd xmm8, xmm13
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm13, xmm11
    palignr xmm13, xmm10, 4
    paddd xmm12, xmm13
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 2 Rounds 32..35
    sha256msg1 xmm5, xmm6
    movdqa xmm13, xmm8
    palignr xmm13, xmm7, 4
    paddd xmm5, xmm13
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm13, xmm12
    palignr xmm13, xmm11, 4
    paddd xmm9, xmm13
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 2 Rounds 36..39
    sha256msg1 xmm6, xmm7
    movdqa xmm13, xmm5
    palignr xmm13, xmm8, 4
    paddd xmm6, xmm13
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm13, xmm9
    palignr xmm13, xmm12, 4
    paddd xmm10, xmm13
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 2 Rounds 40..43
    sha256msg1 xmm7, xmm8
    movdqa xmm13, xmm6
    palignr xmm13, xmm5, 4
    paddd xmm7, xmm13
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm13, xmm10
    palignr xmm13, xmm9, 4
    paddd xmm11, xmm13
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 2 Rounds 44..47
    sha256msg1 xmm8, xmm5
    movdqa xmm13, xmm7
    palignr xmm13, xmm6, 4
    paddd xmm8, xmm13
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm13, xmm11
    palignr xmm13, xmm10, 4
    paddd xmm12, xmm13
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 2 Rounds 48..51
    sha256msg1 xmm5, xmm6
    movdqa xmm13, xmm8
    palignr xmm13, xmm7, 4
    paddd xmm5, xmm13
    sha256msg2 xmm5, xmm8
    sha256msg1 xmm9, xmm10
    movdqa xmm13, xmm12
    palignr xmm13, xmm11, 4
    paddd xmm9, xmm13
    sha256msg2 xmm9, xmm12
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, xmm5
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, xmm9
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 2 Rounds 52..55
    sha256msg1 xmm6, xmm7
    movdqa xmm13, xmm5
    palignr xmm13, xmm8, 4
    paddd xmm6, xmm13
    sha256msg2 xmm6, xmm5
    sha256msg1 xmm10, xmm11
    movdqa xmm13, xmm9
    palignr xmm13, xmm12, 4
    paddd xmm10, xmm13
    sha256msg2 xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, xmm6
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 2 Rounds 56..59
    sha256msg1 xmm7, xmm8
    movdqa xmm13, xmm6
    palignr xmm13, xmm5, 4
    paddd xmm7, xmm13
    sha256msg2 xmm7, xmm6
    sha256msg1 xmm11, xmm12
    movdqa xmm13, xmm10
    palignr xmm13, xmm9, 4
    paddd xmm11, xmm13
    sha256msg2 xmm11, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, xmm7
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, xmm11
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    ; HASH 2 Rounds 60..63
    sha256msg1 xmm8, xmm5
    movdqa xmm13, xmm7
    palignr xmm13, xmm6, 4
    paddd xmm8, xmm13
    sha256msg2 xmm8, xmm7
    sha256msg1 xmm12, xmm9
    movdqa xmm13, xmm11
    palignr xmm13, xmm10, 4
    paddd xmm12, xmm13
    sha256msg2 xmm12, xmm11
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, xmm8
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, xmm12
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0

    ; --- HASH 2 FINALIZE & STORE ---
    test r12, r12
    jz vb_loop_next

    paddd xmm1, xmmword ptr [H2_INIT0]
    paddd xmm2, xmmword ptr [H2_INIT1]
    paddd xmm3, xmmword ptr [H2_INIT0]
    paddd xmm4, xmmword ptr [H2_INIT1]

    movdqa xmm5, xmm1
    shufps xmm5, xmm2, 0bbh
    movdqa xmm6, xmm1
    shufps xmm6, xmm2, 011h
    pshufb xmm5, xmmword ptr [BSWAP_MASK]
    pshufb xmm6, xmmword ptr [BSWAP_MASK]
    mov rdi, rsi
    shl rdi, 5
    add rdi, r12
    movdqu [rdi], xmm5
    movdqu [rdi + 16], xmm6

    movdqa xmm9, xmm3
    shufps xmm9, xmm4, 0bbh
    movdqa xmm10, xmm3
    shufps xmm10, xmm4, 011h
    pshufb xmm9, xmmword ptr [BSWAP_MASK]
    pshufb xmm10, xmmword ptr [BSWAP_MASK]
    movdqu [rdi + 32], xmm9
    movdqu [rdi + 48], xmm10

vb_loop_next:
    add rsi, 2
    cmp rsi, rbx
    jbe vb_loop_start

vb_loop_done:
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
    add rsp, 184
    pop r15
    pop r14
    pop r13
    pop r12
    pop rdi
    pop rsi
    pop rbp
    pop rbx
    ret
masm_variant_b_batch endp
end