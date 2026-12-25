# SHA-256 MESSAGE SCHEDULE DEPENDENCY GRAPH REPORT

**Workload:** Bitcoin Block 1 Message Expansion ($W_{16} \dots W_{63}$)  
**Variable Nonce Location:** Word $W_3$ ($n \in \{0,1\}^{32}$)  

---

## 1. Executive Summary

- **Total Words:** 64 ($W_0 \dots W_63$)
- **Input Words:** 16 ($W_0 \dots W_15$)
- **Expanded Words:** 48 ($W_16 \dots W_63$)
- **Total Variable Words Influenced by $W_3$:** 47 words
- **Fully Constant Expanded Words:** [16, 17] (Words 16 and 17)
- **Variable Expanded Words:** 46 words ($W_18 \dots W_63$)
- **Schedule Operations Total:** 624 ops (48 words $\times$ 13 ops/word)
- **Precomputable Constant Schedule Operations:** 26 ops
- **Nonce-Dependent Schedule Operations:** 598 ops

---

## 2. Structural Injection & Propagation Pathways

In Bitcoin Proof-of-Work, Block 1 message words $W_0, W_1, W_2$ are constant header fields, $W_4..W_{14}$ are deterministic padding, and $W_{15}$ is the length constant (640).
The nonce is injected exclusively at word $W_3$.

### Early Recurrence Behavior:
1. **$W_{16}$:** $\sigma_1(W_{14}) + W_9 + \sigma_0(W_1) + W_0$.
   - **Dependency:** $t-2=14, t-7=9, t-15=1, t-16=0$.
   - **Status:** **100% CONSTANT**. Zero dependence on $W_3$.
2. **$W_{17}$:** $\sigma_1(W_{15}) + W_{10} + \sigma_0(W_2) + W_1$.
   - **Dependency:** $t-2=15, t-7=10, t-15=2, t-16=1$.
   - **Status:** **100% CONSTANT**. Zero dependence on $W_3$.
3. **$W_{18}$:** $\sigma_1(W_{16}) + W_{11} + \sigma_0(W_3) + W_2$.
   - **Dependency:** Enters via $\sigma_0(W_3)$ ($t-15=3$).
   - **Status:** **Non-linear dependence**: $W_{18} = \text{const} + \sigma_0(W_3) \pmod{2^{32}}$.
4. **$W_{19}$:** $\sigma_1(W_{17}) + W_{12} + \sigma_0(W_4) + W_3$.
   - **Dependency:** Enters directly via $W_3$ ($t-16=3$).
   - **Status:** **Pure Linear Shift**: $W_{19} = \text{const} + W_3 \pmod{2^{32}}$.
5. **$W_{20}$:** $\sigma_1(W_{18}) + W_{13} + \sigma_0(W_5) + W_4$.
   - **Dependency:** Enters via $\sigma_1(W_{18}) = \sigma_1(\text{const} + \sigma_0(W_3))$.
6. **$W_{21}$:** $\sigma_1(W_{19}) + W_{14} + \sigma_0(W_6) + W_5$.
   - **Dependency:** Enters via $\sigma_1(W_{19}) = \sigma_1(\text{const} + W_3)$.

---

## 3. Propagation Graph Table ($W_{16} \dots W_{63}$)

| Word $W_t$ | Parents $(t-2, t-7, t-15, t-16)$ | Variable Parents | Is Variable? | Derivation Formula |
|---|---|---|---|---|
| $W_{16}$ | $W_{14}, W_{9}, W_{1}, W_{0}$ | None (Constant) | **NO** | `sigma1(W_14) + W_9 + sigma0(W_1) + W_0` |
| $W_{17}$ | $W_{15}, W_{10}, W_{2}, W_{1}$ | None (Constant) | **NO** | `sigma1(W_15) + W_10 + sigma0(W_2) + W_1` |
| $W_{18}$ | $W_{16}, W_{11}, W_{3}, W_{2}$ | W_3 | **YES** | `sigma1(W_16) + W_11 + sigma0(W_3) + W_2` |
| $W_{19}$ | $W_{17}, W_{12}, W_{4}, W_{3}$ | W_3 | **YES** | `sigma1(W_17) + W_12 + sigma0(W_4) + W_3` |
| $W_{20}$ | $W_{18}, W_{13}, W_{5}, W_{4}$ | W_18 | **YES** | `sigma1(W_18) + W_13 + sigma0(W_5) + W_4` |
| $W_{21}$ | $W_{19}, W_{14}, W_{6}, W_{5}$ | W_19 | **YES** | `sigma1(W_19) + W_14 + sigma0(W_6) + W_5` |
| $W_{22}$ | $W_{20}, W_{15}, W_{7}, W_{6}$ | W_20 | **YES** | `sigma1(W_20) + W_15 + sigma0(W_7) + W_6` |
| $W_{23}$ | $W_{21}, W_{16}, W_{8}, W_{7}$ | W_21 | **YES** | `sigma1(W_21) + W_16 + sigma0(W_8) + W_7` |
| $W_{24}$ | $W_{22}, W_{17}, W_{9}, W_{8}$ | W_22 | **YES** | `sigma1(W_22) + W_17 + sigma0(W_9) + W_8` |
| $W_{25}$ | $W_{23}, W_{18}, W_{10}, W_{9}$ | W_23, W_18 | **YES** | `sigma1(W_23) + W_18 + sigma0(W_10) + W_9` |
| $W_{26}$ | $W_{24}, W_{19}, W_{11}, W_{10}$ | W_24, W_19 | **YES** | `sigma1(W_24) + W_19 + sigma0(W_11) + W_10` |
| $W_{27}$ | $W_{25}, W_{20}, W_{12}, W_{11}$ | W_25, W_20 | **YES** | `sigma1(W_25) + W_20 + sigma0(W_12) + W_11` |
| $W_{28}$ | $W_{26}, W_{21}, W_{13}, W_{12}$ | W_26, W_21 | **YES** | `sigma1(W_26) + W_21 + sigma0(W_13) + W_12` |
| $W_{29}$ | $W_{27}, W_{22}, W_{14}, W_{13}$ | W_27, W_22 | **YES** | `sigma1(W_27) + W_22 + sigma0(W_14) + W_13` |
| $W_{30}$ | $W_{28}, W_{23}, W_{15}, W_{14}$ | W_28, W_23 | **YES** | `sigma1(W_28) + W_23 + sigma0(W_15) + W_14` |
| $W_{31}$ | $W_{29}, W_{24}, W_{16}, W_{15}$ | W_29, W_24 | **YES** | `sigma1(W_29) + W_24 + sigma0(W_16) + W_15` |
| $W_{32}$ | $W_{30}, W_{25}, W_{17}, W_{16}$ | W_30, W_25 | **YES** | `sigma1(W_30) + W_25 + sigma0(W_17) + W_16` |
| $W_{33}$ | $W_{31}, W_{26}, W_{18}, W_{17}$ | W_31, W_26, W_18 | **YES** | `sigma1(W_31) + W_26 + sigma0(W_18) + W_17` |
| $W_{34}$ | $W_{32}, W_{27}, W_{19}, W_{18}$ | W_32, W_27, W_19, W_18 | **YES** | `sigma1(W_32) + W_27 + sigma0(W_19) + W_18` |
| $W_{35}$ | $W_{33}, W_{28}, W_{20}, W_{19}$ | W_33, W_28, W_20, W_19 | **YES** | `sigma1(W_33) + W_28 + sigma0(W_20) + W_19` |
| $W_{36}$ | $W_{34}, W_{29}, W_{21}, W_{20}$ | W_34, W_29, W_21, W_20 | **YES** | `sigma1(W_34) + W_29 + sigma0(W_21) + W_20` |
| $W_{37}$ | $W_{35}, W_{30}, W_{22}, W_{21}$ | W_35, W_30, W_22, W_21 | **YES** | `sigma1(W_35) + W_30 + sigma0(W_22) + W_21` |
| $W_{38}$ | $W_{36}, W_{31}, W_{23}, W_{22}$ | W_36, W_31, W_23, W_22 | **YES** | `sigma1(W_36) + W_31 + sigma0(W_23) + W_22` |
| $W_{39}$ | $W_{37}, W_{32}, W_{24}, W_{23}$ | W_37, W_32, W_24, W_23 | **YES** | `sigma1(W_37) + W_32 + sigma0(W_24) + W_23` |
| $W_{40}$ | $W_{38}, W_{33}, W_{25}, W_{24}$ | W_38, W_33, W_25, W_24 | **YES** | `sigma1(W_38) + W_33 + sigma0(W_25) + W_24` |
| $W_{41}$ | $W_{39}, W_{34}, W_{26}, W_{25}$ | W_39, W_34, W_26, W_25 | **YES** | `sigma1(W_39) + W_34 + sigma0(W_26) + W_25` |
| $W_{42}$ | $W_{40}, W_{35}, W_{27}, W_{26}$ | W_40, W_35, W_27, W_26 | **YES** | `sigma1(W_40) + W_35 + sigma0(W_27) + W_26` |
| $W_{43}$ | $W_{41}, W_{36}, W_{28}, W_{27}$ | W_41, W_36, W_28, W_27 | **YES** | `sigma1(W_41) + W_36 + sigma0(W_28) + W_27` |
| $W_{44}$ | $W_{42}, W_{37}, W_{29}, W_{28}$ | W_42, W_37, W_29, W_28 | **YES** | `sigma1(W_42) + W_37 + sigma0(W_29) + W_28` |
| $W_{45}$ | $W_{43}, W_{38}, W_{30}, W_{29}$ | W_43, W_38, W_30, W_29 | **YES** | `sigma1(W_43) + W_38 + sigma0(W_30) + W_29` |
| $W_{46}$ | $W_{44}, W_{39}, W_{31}, W_{30}$ | W_44, W_39, W_31, W_30 | **YES** | `sigma1(W_44) + W_39 + sigma0(W_31) + W_30` |
| $W_{47}$ | $W_{45}, W_{40}, W_{32}, W_{31}$ | W_45, W_40, W_32, W_31 | **YES** | `sigma1(W_45) + W_40 + sigma0(W_32) + W_31` |
| $W_{48}$ | $W_{46}, W_{41}, W_{33}, W_{32}$ | W_46, W_41, W_33, W_32 | **YES** | `sigma1(W_46) + W_41 + sigma0(W_33) + W_32` |
| $W_{49}$ | $W_{47}, W_{42}, W_{34}, W_{33}$ | W_47, W_42, W_34, W_33 | **YES** | `sigma1(W_47) + W_42 + sigma0(W_34) + W_33` |
| $W_{50}$ | $W_{48}, W_{43}, W_{35}, W_{34}$ | W_48, W_43, W_35, W_34 | **YES** | `sigma1(W_48) + W_43 + sigma0(W_35) + W_34` |
| $W_{51}$ | $W_{49}, W_{44}, W_{36}, W_{35}$ | W_49, W_44, W_36, W_35 | **YES** | `sigma1(W_49) + W_44 + sigma0(W_36) + W_35` |
| $W_{52}$ | $W_{50}, W_{45}, W_{37}, W_{36}$ | W_50, W_45, W_37, W_36 | **YES** | `sigma1(W_50) + W_45 + sigma0(W_37) + W_36` |
| $W_{53}$ | $W_{51}, W_{46}, W_{38}, W_{37}$ | W_51, W_46, W_38, W_37 | **YES** | `sigma1(W_51) + W_46 + sigma0(W_38) + W_37` |
| $W_{54}$ | $W_{52}, W_{47}, W_{39}, W_{38}$ | W_52, W_47, W_39, W_38 | **YES** | `sigma1(W_52) + W_47 + sigma0(W_39) + W_38` |
| $W_{55}$ | $W_{53}, W_{48}, W_{40}, W_{39}$ | W_53, W_48, W_40, W_39 | **YES** | `sigma1(W_53) + W_48 + sigma0(W_40) + W_39` |
| $W_{56}$ | $W_{54}, W_{49}, W_{41}, W_{40}$ | W_54, W_49, W_41, W_40 | **YES** | `sigma1(W_54) + W_49 + sigma0(W_41) + W_40` |
| $W_{57}$ | $W_{55}, W_{50}, W_{42}, W_{41}$ | W_55, W_50, W_42, W_41 | **YES** | `sigma1(W_55) + W_50 + sigma0(W_42) + W_41` |
| $W_{58}$ | $W_{56}, W_{51}, W_{43}, W_{42}$ | W_56, W_51, W_43, W_42 | **YES** | `sigma1(W_56) + W_51 + sigma0(W_43) + W_42` |
| $W_{59}$ | $W_{57}, W_{52}, W_{44}, W_{43}$ | W_57, W_52, W_44, W_43 | **YES** | `sigma1(W_57) + W_52 + sigma0(W_44) + W_43` |
| $W_{60}$ | $W_{58}, W_{53}, W_{45}, W_{44}$ | W_58, W_53, W_45, W_44 | **YES** | `sigma1(W_58) + W_53 + sigma0(W_45) + W_44` |
| $W_{61}$ | $W_{59}, W_{54}, W_{46}, W_{45}$ | W_59, W_54, W_46, W_45 | **YES** | `sigma1(W_59) + W_54 + sigma0(W_46) + W_45` |
| $W_{62}$ | $W_{60}, W_{55}, W_{47}, W_{46}$ | W_60, W_55, W_47, W_46 | **YES** | `sigma1(W_60) + W_55 + sigma0(W_47) + W_46` |
| $W_{63}$ | $W_{61}, W_{56}, W_{48}, W_{47}$ | W_61, W_56, W_48, W_47 | **YES** | `sigma1(W_61) + W_56 + sigma0(W_48) + W_47` |

---

## 4. Architectural Implication

- The precomputation of $W_{16}$ and $W_{17}$ saves exactly 26 logical operations per candidate.
- From $W_{18}$ through $W_{63}$, all 46 words depend on $W_3$.
- Because $\sigma_0$ and $\sigma_1$ contain bitwise rotations and right shifts, while the recurrence combines them through modular addition $\pmod{2^{32}}$, the message schedule rapidly diffuses the 32 nonce bits across all subsequent words.