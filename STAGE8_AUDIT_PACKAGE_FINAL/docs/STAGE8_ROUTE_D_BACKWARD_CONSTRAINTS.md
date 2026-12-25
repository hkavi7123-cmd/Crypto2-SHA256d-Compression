# STAGE 8 — ROUTE D: EXACT BACKWARD CONSTRAINT PROPAGATION

## 1. Objective and Premise

Route D investigated whether the target constraint $H < T$ could be propagated backward from round 64 through the compression function to constrain predecessor states or filter invalid nonce subtrees early.

---

## 2. Inversion Mechanics and Branching Factors

### Step 0: Round 64 -> Round 61
As established by the shift-register identity $h_{64} = e_{61}$:
$$H_7 = 0 \iff e_{61} = 0xA41F32E7$$
This yields exactly **one 32-bit equality constraint** on register $e$ at round 61.
The remaining 7 registers ($a, b, c, d, f, g, h$) have 224 degrees of freedom.

### Step 1: Inverting Round 60
At round 60:
$$e_{61} = (d_{60} + T_{1,60}) \bmod 2^{32} = 0xA41F32E7$$
where:
$$T_{1,60} = h_{60} + \Sigma_1(e_{60}) + \text{Ch}(e_{60}, f_{60}, g_{60}) + K_{60} + W_{60}$$
Notice:
1. For every choice of $d_{60} \in [0, 2^{32}-1]$, there exists a unique value of $T_{1,60} = 0xA41F32E7 - d_{60} \pmod{2^{32}}$.
2. $T_{1,60}$ depends nonlinearly on 4 state words and 1 message word ($W_{60}$).
3. The preimage set of predecessor states satisfying this single constraint has cardinality:
   $$|\mathcal{S}_{60}| = 2^{256 - 32 + 32} = 2^{256}$$
The branching factor is **$2^{32}$ per backward round**.

---

## 3. Measured Explosion Boundary

Using [backward_constraints.py](file:///d:/crypto2/stage8/route_d_backward/backward_constraints.py):

| Backward Step | Round | Constraints | Constrained Bits | Predecessor Solution Space | Tractability |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **0** | Round 61 | 1 | 32 | $2^{224}$ | **Tractable** (Identity check) |
| **1** | Round 60 | 1 | 32 | $2^{256}$ | **Infeasible** (Branch factor $2^{32}$) |
| **2** | Round 59 | 1 | 32 | $2^{288}$ | **Infeasible** (Branch factor $2^{64}$) |
| **3** | Round 58 | 1 | 32 | $2^{320}$ | **Infeasible** (Branch factor $2^{96}$) |

---

## 4. Evaluation and Kill Decision

- **Status**: **KILLED**
- **Failure Cause**: Predecessor state spaces expand exponentially by a factor of $2^{32}$ for each backward step due to the underdetermined nature of ARX addition and non-linear bitwise multiplexers ($\text{Ch}$).
- **Conclusion**: Backward constraint propagation is strictly limited to the round-61 identity check. Inverting earlier rounds is computationally and memory-wise intractable.
