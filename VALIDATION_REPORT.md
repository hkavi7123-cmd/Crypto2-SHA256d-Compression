# Validation Report — Crypto2

## Exactness Summary
| Verification Stage | Scope | Mismatches | FP / FN | Status |
|---|---|---:|---:|---|
| Stage 70 | All 8 truth-table rows + 10,000 random 32-bit triples + 96 SHA-256d evals | 0 | 0 / 0 | `PASS` |
| Stage 73 | 108 checkpoints (6 headers, edge nonces `0`, `1`, `0x7FFFFFFF`, `0x80000000`, `0xFFFFFFFE`, `0xFFFFFFFF`) | 0 | 0 / 0 | `PASS` |
| Stage 74 | 4 standard SHA-256 vectors + 512 3-way SHA-256d evals (384 real + 128 random) | 0 | 0 / 0 | `PASS` |
| Stage 98 | 6,820 cleanroom 3-way evals (real, boundary, 6,144 vectorized, 256 random) | 0 | 0 / 0 | `PASS` |
| Stage 99 | 12,288 vectorized evals vs `hashlib` (6 headers × 2,048 nonces) | 0 | 0 / 0 | `PASS` |

## Statistical Error Bounds (Stage 99, `N = 12,288`, `k = 0`)
- **One-sided Clopper-Pearson upper error bound (95% confidence):** `p ≤ 0.000244`
- **One-sided Clopper-Pearson upper error bound (99% confidence):** `p ≤ 0.000375`
- **Wilson 95% score interval:** `[0.000000, 0.000313]`

## Real Bitcoin Header Fixtures Note
- **Genesis, Block 1, Block 2, Block 3, Block 4:** Valid mined Bitcoin block headers meeting their `nBits` PoW targets.
- **Block 170 fixture (`known_vectors.json`):** Valid deterministic hash test vector matching its recorded `expected_hash_hex` (`bda70d7ecdf60f6c...`), but does **not** meet its `nBits` PoW target (`is_valid_block = False`).

## Bugs Discovered & Fixed During Validation
1. Historical Stage 63/64/65 manual op-count errors (`4,264` claimed vs `4,297` reconciled legacy / `4,233` strict primitive).
2. Stage 74 previously checked `len(digest) != 32` instead of comparing actual digests.
3. Stage 98 previously fell back to `ref_digest` and reset `cleanroom_mismatches = 0` inside the mismatch branch.
4. Stage 86 NumPy 2.5.4 `np.column_stack` silently converted `>u4` back to little-endian `<u4` (caught live by Stage 98/99; fixed by calling `.astype(">u4")` after stacking).
5. Stage 74 passed raw `bytes` instead of 16 unpacked big-endian words to `sha256_compress_with_trace` (caught live; fixed with `struct.unpack(">16I", ...)`).
