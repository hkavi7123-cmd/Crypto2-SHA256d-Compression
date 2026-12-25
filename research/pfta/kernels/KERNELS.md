# Exact HCC SHA-256d Kernel Architecture

## 1. Frozen Physical Primitive
The computational primitive is the frozen, exact 2-Way SHA-NI kernel (`kernel_energy_opt.asm` / `kernel_candidate_D.asm`):
- Intel SHA-NI Vector Instructions: `sha256rnds2`, `sha256msg1`, `sha256msg2`.
- Precomputed Round Constant Fusion: Eliminates vector addition and shuffle instructions in rounds 0..15.
- Shared `<XMM0>` Key Execution: Two parallel nonces share identical round key registers.
- In-Register Hash 1 $\rightarrow$ Hash 2 State Transition: Zero L1 cache spills.

## 2. Adaptation Layer
`src/pfta/hcc_interface.c` exports:
- `bool hcc_sha256d(const uint8_t header[80], uint8_t digest[32])`
- `void hcc_sha256d_batch(const uint8_t header76[76], uint32_t start_nonce, uint32_t count, uint8_t *out_digests)`
Odd nonces and non-SHA-NI fallback are managed seamlessly by the adapter without modifying kernel assembly.
