# STAGE 8 — EXACTNESS AND VERIFICATION REPORT

## 1. Zero-Error Mandate

Every optimization developed in Stage 8 was subjected to rigorous zero-error testing:
$$P_{\text{new}}(x) \equiv P_{\text{SHA256}}(x) \quad \forall x$$
where $P(x) = [\text{SHA256}(\text{SHA256}(x)) < T]$.

No probabilistic heuristics, approximations, statistical pruning, or lossy relaxations were permitted.

---

## 2. Test Battery Results

The Stage 8 verification suite ([test_stage8_all.py](file:///d:/crypto2/tests/test_stage8_all.py)) executed 7 rigorous verification levels:

| Level | Test Category | Sample Count | False Positives | False Negatives | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Level 1** | NIST SHA-256 Known-Answer Tests | 4 vectors (empty, abc, 448-bit, long) | 0 | 0 | **PASS** |
| **Level 2** | Random Messages vs `hashlib` | 10,000 random byte messages | 0 | 0 | **PASS** |
| **Level 3** | Random PoW Candidate Nonces | 100,000 candidate headers | 0 | 0 | **PASS** |
| **Level 4** | Boundary Targets | 10 targets ($T \in \{0, 1, 2^{32}, 2^{64}, 2^{128}, 2^{224}, 2^{256}-1, H_{\text{gen}}\pm 1\}$) | 0 | 0 | **PASS** |
| **Level 5** | Bitcoin Genesis Block | Known 80-byte header | 0 | 0 | **PASS** |
| **Level 6** | Specialized Hash 2 Message Expansion | 10,000 random inputs | 0 | 0 | **PASS** |
| **Level 7** | Mathematical Identity $h_{64} == e_{61}$ | 5,000 compression blocks | 0 | 0 | **PASS** |

Total tests executed: **7/7 levels passed** with **FP = 0** and **FN = 0**.

---

## 3. Mathematical Proof of Exactness for Core Primitives

### A. Second-Hash Padding and Expansion Equivalence
In Bitcoin double-SHA256, the second compression input length is identically 32 bytes (256 bits).
Standard FIPS 180-4 padding specifies:
- Word 8: `0x80000000`
- Words 9..14: `0x00000000`
- Word 15: `0x00000100` (length in bits)

Since $\sigma_0(0) = 0$ and $\sigma_1(0) = 0$, all message recurrence additions with zero words reduce identically to the identity element ($x + 0 \equiv x$). Constant terms $\sigma_1(0x100), \sigma_0(0x80000000), \sigma_0(0x100)$ are algebraically folded at compile time.
Hence, the specialized expansion is bit-for-bit identical to standard expansion across all $2^{256}$ possible intermediate hashes.

### B. Round-61 Early Lexicographic Rejection
Because $H_7 = 0x5BE0CD19 + e_{61} \pmod{2^{32}}$, and $I = H_7 \cdot 2^{224} + \dots + H_0$, any target $T < 2^{224}$ requires $H_7 = 0$.
If $e_{61} \ne 0xA41F32E7$, then $H_7 \ne 0 \implies H_7 \ge 1 \implies I \ge 2^{224} > T$.
Hence, early rejection at round 61 produces strictly zero false rejections (FN = 0).
When $e_{61} == 0xA41F32E7$, full evaluation of rounds 61..63 is triggered, preventing false acceptances (FP = 0).
