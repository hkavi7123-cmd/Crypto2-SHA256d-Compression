; 4-WAY SHA-NI ASSEMBLY KERNEL
; Quad-lane execution processing 4 independent nonces per iteration
; Microarchitecture: Intel Core 12th Gen Gracemont / Golden Cove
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
public masm_shani_4way_batch

masm_shani_4way_batch proc frame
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
    sub rsp, 360
    .allocstack 360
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

    mov r10d, dword ptr [rsp + 424 + 40]  ; start_nonce
    mov r11d, dword ptr [rsp + 424 + 48]  ; count
    mov r12, qword ptr [rsp + 424 + 56]   ; out_digests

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
    cmp r11d, 4
    jb loop_done_4w
    mov rbx, r11
    sub rbx, 3                   ; count - 3

align 16
loop_start_4w:
    ; Compute n0..n3 into m0_0..m0_3 (xmm9..xmm12)
    lea eax, [r10 + rsi]
    bswap eax
    movdqa xmm9, [rsp + 192]
    pinsrd xmm9, eax, 3          ; m0_0

    lea eax, [r10 + rsi + 1]
    bswap eax
    movdqa xmm10, [rsp + 192]
    pinsrd xmm10, eax, 3         ; m0_1

    lea eax, [r10 + rsi + 2]
    bswap eax
    movdqa xmm11, [rsp + 192]
    pinsrd xmm11, eax, 3         ; m0_2

    lea eax, [r10 + rsi + 3]
    bswap eax
    movdqa xmm12, [rsp + 192]
    pinsrd xmm12, eax, 3         ; m0_3

    ; Initialize message constants for Lanes 2 & 3 in stack
    movdqa xmm0, xmmword ptr [C_PAD_80]
    movdqa [rsp + 208], xmm0     ; m1_2
    movdqa [rsp + 224], xmm0     ; m1_3
    pxor xmm0, xmm0
    movdqa [rsp + 240], xmm0     ; m2_2
    movdqa [rsp + 256], xmm0     ; m2_3
    movdqa xmm0, xmmword ptr [C_PAD_H1_LEN]
    movdqa [rsp + 272], xmm0     ; m3_2
    movdqa [rsp + 288], xmm0     ; m3_3
    movdqa [rsp + 304], xmm11    ; m0_2 saved
    movdqa [rsp + 320], xmm12    ; m0_3 saved

    ; State init for all 4 lanes:
    ; Lane 0: s0_0=xmm1, s1_0=xmm2
    ; Lane 1: s0_1=xmm3, s1_1=xmm4
    ; Lane 2: s0_2=xmm5, s1_2=xmm6
    ; Lane 3: s0_3=xmm7, s1_3=xmm8
    movdqa xmm1, [rsp + 160]      ; mid0
    movdqa xmm2, [rsp + 176]      ; mid1
    movdqa xmm3, xmm1
    movdqa xmm4, xmm2
    movdqa xmm5, xmm1
    movdqa xmm6, xmm2
    movdqa xmm7, xmm1
    movdqa xmm8, xmm2

    ; --- HASH 1 ROUNDS 0..15 (4-WAY) ---
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm9, xmmword ptr [C_PAD_80]
    movdqa xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    pxor xmm9, xmm9
    pxor xmm10, xmm10
    movdqa xmm0, xmmword ptr [K256_TABLE + 32]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 32]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 32]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 32]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm9, xmmword ptr [C_PAD_H1_LEN]
    movdqa xmm10, xmm9
    movdqa xmm0, xmmword ptr [K256_TABLE + 48]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 48]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 48]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 48]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; --- HASH 1 ROUNDS 16..63 (4-WAY WITH SPILL BUFFER) ---
    ; Round 16..19
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; Round 20..23
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; Round 24..27
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; Round 28..31
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; Round 32..35
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; Round 36..39
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; Round 40..43
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; Round 44..47
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; Round 48..51
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; Round 52..55
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; Round 56..59
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; Round 60..63
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    ; --- HASH 1 FINALIZE (4-WAY) ---
    paddd xmm1, [rsp + 160]
    paddd xmm2, [rsp + 176]
    paddd xmm3, [rsp + 160]
    paddd xmm4, [rsp + 176]
    paddd xmm5, [rsp + 160]
    paddd xmm6, [rsp + 176]
    paddd xmm7, [rsp + 160]
    paddd xmm8, [rsp + 176]

    ; Form Hash 2 message schedules
    movdqa xmm9, xmm1
    shufps xmm9, xmm2, 0bbh      ; m0_0
    movdqa xmm10, xmm3
    shufps xmm10, xmm4, 0bbh     ; m0_1
    movdqa xmm0, xmm5
    shufps xmm0, xmm6, 0bbh
    movdqa [rsp + 304], xmm0     ; m0_2
    movdqa xmm0, xmm7
    shufps xmm0, xmm8, 0bbh
    movdqa [rsp + 320], xmm0     ; m0_3

    ; Reset states to H256_INIT
    movdqa xmm1, xmmword ptr [H256_INIT0]
    movdqa xmm2, xmmword ptr [H256_INIT1]
    movdqa xmm3, xmm1
    movdqa xmm4, xmm2
    movdqa xmm5, xmm1
    movdqa xmm6, xmm2
    movdqa xmm7, xmm1
    movdqa xmm8, xmm2

    ; --- HASH 2 ROUNDS 0..63 (4-WAY) ---
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 0]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 16]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 32]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 32]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 32]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 32]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 48]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 48]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 48]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 48]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 64]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 80]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 96]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 112]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 128]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 144]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 160]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 176]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 192]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 208]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 224]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, xmm9
    sha256rnds2 xmm2, xmm1, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm1, xmm2, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, xmm10
    sha256rnds2 xmm4, xmm3, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm3, xmm4, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, [rsp + 304]
    sha256rnds2 xmm6, xmm5, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm5, xmm6, xmm0
    movdqa xmm0, xmmword ptr [K256_TABLE + 240]
    paddd xmm0, [rsp + 320]
    sha256rnds2 xmm8, xmm7, xmm0
    pshufd xmm0, xmm0, 0Eh
    sha256rnds2 xmm7, xmm8, xmm0

    ; Hash 2 Finalize
    paddd xmm1, xmmword ptr [H256_INIT0]
    paddd xmm2, xmmword ptr [H256_INIT1]
    paddd xmm3, xmmword ptr [H256_INIT0]
    paddd xmm4, xmmword ptr [H256_INIT1]
    paddd xmm5, xmmword ptr [H256_INIT0]
    paddd xmm6, xmmword ptr [H256_INIT1]
    paddd xmm7, xmmword ptr [H256_INIT0]
    paddd xmm8, xmmword ptr [H256_INIT1]

    test r12, r12
    jz loop_next_4w

    ; Unpack 4 digests (32 bytes * 4 = 128 bytes)
    movdqa xmm0, xmmword ptr [BSWAP_MASK]
    ; Lane 0
    movdqa xmm9, xmm1
    punpcklqdq xmm9, xmm2
    punpckhqdq xmm1, xmm2
    pshufb xmm9, xmm0
    pshufb xmm1, xmm0
    movdqu [r12 + 0], xmm9
    movdqu [r12 + 16], xmm1
    ; Lane 1
    movdqa xmm9, xmm3
    punpcklqdq xmm9, xmm4
    punpckhqdq xmm3, xmm4
    pshufb xmm9, xmm0
    pshufb xmm3, xmm0
    movdqu [r12 + 32], xmm9
    movdqu [r12 + 48], xmm3
    ; Lane 2
    movdqa xmm9, xmm5
    punpcklqdq xmm9, xmm6
    punpckhqdq xmm5, xmm6
    pshufb xmm9, xmm0
    pshufb xmm5, xmm0
    movdqu [r12 + 64], xmm9
    movdqu [r12 + 80], xmm5
    ; Lane 3
    movdqa xmm9, xmm7
    punpcklqdq xmm9, xmm8
    punpckhqdq xmm7, xmm8
    pshufb xmm9, xmm0
    pshufb xmm7, xmm0
    movdqu [r12 + 96], xmm9
    movdqu [r12 + 112], xmm7
    add r12, 128

loop_next_4w:
    add rsi, 4
    cmp rsi, rbx
    jb loop_start_4w

loop_done_4w:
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
    add rsp, 360
    pop r15
    pop r14
    pop r13
    pop r12
    pop rdi
    pop rsi
    pop rbp
    pop rbx
    ret
masm_shani_4way_batch endp
end