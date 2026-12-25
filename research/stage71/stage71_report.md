# Stage 71: Bit-Level Algebraic Decomposition

- **Outcome:** `PASS`
- **Hypothesis Status:** `FALSIFIED`
- **ANF Degrees:** Ch=2, Maj=2, Add MSB={'3_bit_add_msb_deg': 2, '4_bit_add_msb_deg': 3, '5_bit_add_msb_deg': 4, '6_bit_add_msb_deg': 5, '7_bit_add_msb_deg': 6, '8_bit_add_msb_deg': 7}
- **P1 Avalanche (% bits flipped):** `{'round_3': 0.0, 'round_4': 1.51, 'round_5': 9.67, 'round_6': 21.42, 'round_7': 33.26, 'round_8': 44.26, 'round_9': 48.57, 'round_10': 49.44, 'round_11': 49.74, 'round_12': 49.61}`
- **P2 Avalanche (% bits flipped):** `{'round_0': 0.0, 'round_1': 12.13, 'round_2': 24.82, 'round_3': 37.39, 'round_4': 50.18, 'round_5': 50.28}`
- **Additional Ops Saved:** `0`

## Findings
Reduced-width ANF confirms Ch and Maj have degree 2 and 2, and modular addition MSB reaches maximum degree w for widths 3..8 ({'3_bit_add_msb_deg': 2, '4_bit_add_msb_deg': 3, '5_bit_add_msb_deg': 4, '6_bit_add_msb_deg': 5, '7_bit_add_msb_deg': 6, '8_bit_add_msb_deg': 7}). At full 32-bit width, single-bit nonce flips diffuse to 44.26% Hamming distance by P1 Round 8 and 24.82% by P2 Round 2. Bit-level ANF decomposition yields 0 additional ops saved (FALSIFIED).
