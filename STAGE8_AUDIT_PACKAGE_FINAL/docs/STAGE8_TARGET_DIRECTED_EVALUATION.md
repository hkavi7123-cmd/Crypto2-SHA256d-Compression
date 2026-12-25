# STAGE 8 — TARGET-DIRECTED PROOF-OF-WORK EVALUATION

## 1. Central Paradigm Shift

In Stages 1 through 7, the research objective was defined as:
$$\min C(\text{SHA256}(x)) \quad \text{such that} \quad H_{\text{new}}(x) = H_{\text{ref}}(x)$$
This asked: *How can the full 256-bit SHA-256 state transformation be computed with fewer operations?*

Stage 8 reframes the core mathematical question:
$$\min C(P_T(x)) \quad \text{such that} \quad P_T(x) \equiv [\text{SHA256}(\text{SHA256}(x)) < T]$$
This asks: **Can the exact PoW acceptance/rejection predicate be decided without computing the full 256-bit hash for every candidate?**

---

## 2. Theoretical Anatomy of Bitcoin PoW

In Bitcoin-style double-SHA256:
$$H(x) = \text{SHA256}(\text{SHA256}(\text{header}_{80}))$$
The 32-byte hash is interpreted as an unsigned 256-bit integer $I$ in little-endian byte order:
$$I = \sum_{i=0}^7 H_i^{(2)} \cdot 2^{32 \cdot i}$$
where $H_7^{(2)}$ constitutes the most significant 32-bit word (MSW).

For any target $T$ requiring at least 32 leading zero bits (all real-world PoW difficulties):
$$I < T \implies H_7^{(2)} = 0$$
If $H_7^{(2)} \ne 0$, then $I \ge T$ with 100% mathematical certainty.

---

## 3. The Round-61 Algebraic Shortcut

In SHA-256 compression, the final word $H_7$ satisfies:
$$H_7 = H_{\text{init}}[7] + h_{64} \pmod{2^{32}}$$
From the shift-register structure of SHA-256 state updates ($h_{t+1} = g_t = f_{t-1} = e_{t-2}$):
$$h_{64} = e_{61}$$
Therefore:
$$H_7 = 0x5BE0CD19 + e_{61} \pmod{2^{32}}$$
$$H_7 = 0 \iff e_{61} \equiv -0x5BE0CD19 \equiv 0xA41F32E7 \pmod{2^{32}}$$

Because $e_{61}$ is produced at the conclusion of round 60 (as register $e$ entering round 61), testing $e == 0xA41F32E7$ provides an **exact, zero-error lexicographic certificate**:
1. If $e_{61} \ne 0xA41F32E7$: Candidate is rejected immediately. Rounds 61, 62, 63, and the 8 feed-forward additions are completely skipped.
2. If $e_{61} == 0xA41F32E7$: Full evaluation continues to verify remaining words against target.

### Rejection Probability
For pseudorandom outputs:
$$P(\text{Reject at Round 61}) = 1 - 2^{-32} \approx 99.9999999767\%$$

---

## 4. Synthesis of Target-Directed Specialization

Combining target-directed early rejection with fixed-geometry optimizations yields the complete Stage 8 evaluation pipeline:
1. **Block 0 Midstate Precomputation**: Precomputes Block 0 (64 rounds) once per header template.
2. **Block 1 DRDP Evaluation**: Evaluates Block 1 using the balanced associative adder tree (1532 ops vs 1672 ops).
3. **Hash 2 Padding & Expansion Specialization**: Fixed padding ($W_8=0x80000000, W_{9..14}=0, W_{15}=0x100$) eliminates 61 operations in the message schedule and 8 additions in rounds 8..15.
4. **Round-61 Early Exit**: Terminates 99.99999998% of all candidates at round 61.

Total abstract operations per candidate: **3540 operations** (vs 3856 midstate baseline, and 5144 naive reference).
Fundamental gain: **1.0893x** vs midstate baseline (**1.4531x** vs naive reference).
