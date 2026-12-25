# STAGE 8 — ROUTE E: BIDIRECTIONAL / MEET-IN-THE-MIDDLE DECOMPOSITION

## 1. Objective and Premise

Route E investigated whether the double-SHA-256 structure admits a bidirectional Meet-in-the-Middle (MITM) decomposition where forward states from nonces meet backward states constrained by the target condition $H < T$.

---

## 2. Reduced-Width vs Full-Width Complexity

### A. Reduced-Width Demonstration ($w=4$, 32-bit state)
On a 4-bit reduced model ([mitm_decomposition.py](file:///d:/crypto2/stage8/route_e_mitm/mitm_decomposition.py)):
- Total state bits: $8 \times 4 = 32$ bits.
- Meeting point space: 32 bits.
- Table entries: $2^{16} = 65,536$.
- Table memory: ~512 KB.
- Search cost: $2 \times 65,536$ operations.
- Feasibility: Easily tractable on consumer hardware.

### B. Full-Width SHA-256 Scaling ($w=32$, 256-bit state)
When scaled to standard 256-bit SHA-256:
- State size: 256 bits.
- Optimal meeting point partition: 128 forward rounds / 128 backward rounds.
- Forward table entries: $2^{128} \approx 3.4 \times 10^{38}$.
- Memory required: $2^{128} \times 32 \text{ bytes} \approx 1.09 \times 10^{40} \text{ bytes}$ ($\sim 10^{28}$ Petabytes).
- Time complexity: $O(2^{128})$ operations.

---

## 3. Comparison with Forward PoW Scanning

For a typical PoW target requiring 32 leading zero bits (e.g. difficulty 1):
$$\text{Expected Forward Nonce Evaluations} = 2^{32} \approx 4.29 \times 10^9 \text{ hashes}$$

Comparing MITM against standard forward scanning:
$$\frac{\text{MITM Time Complexity}}{\text{Forward Scan Cost}} = \frac{2^{128}}{2^{32}} = 2^{96} \approx 7.92 \times 10^{28}\times \textbf{ MORE WORK}$$

MITM requires $10^{28}$ times more operations and astronomically impossible physical memory compared to direct forward scanning.

---

## 4. Evaluation and Kill Decision

- **Status**: **KILLED**
- **Failure Cause**: State space cardinality ($2^{256}$) makes MITM tables ($O(2^{128})$) exponentially larger than the PoW target hardness ($2^{32}$). Reduced-width speedups do not transfer to full-width cryptanalysis.
- **Conclusion**: Bidirectional MITM is fundamentally inapplicable to SHA-256 PoW.
