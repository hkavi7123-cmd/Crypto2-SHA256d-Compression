# PFTA Controller Architecture: Power-Freed Throughput Amplification

## 1. Mathematical Formulation
PFTA attempts to transform energy compression ($K_E = E_{\text{baseline}} / E_{\text{HCC}}$) into real nonce throughput amplification ($K_H = H_{\text{PFTA}} / H_{\text{baseline}}$) subject to physical power limits ($P_{\text{budget}}$):

$$H_{\text{energy}} = \frac{P_{\text{budget}}}{E_{\text{HCC}}}$$

Actual physical throughput is bounded by the min-operator across all physical bottlenecks:

$$H_{\text{actual}} = \min(H_{\text{energy}}, H_{\text{compute}}, H_{\text{memory}}, H_{\text{interconnect}}, H_{\text{thermal}})$$

## 2. Dynamic State Machine
At control interval $\Delta t = 50\text{ ms}$:
1. Sample package power $P_{\text{actual}}$ via Windows PDH Intel RAPL telemetry (`rapl_package0_pkg`).
2. Calculate headroom:
   $$P_{\text{headroom}} = P_{\text{limit}} - P_{\text{actual}}, \quad P_{\text{limit}} = P_{\text{budget}} \times \text{safety\_margin}$$
3. State Transitions:
   - $P_{\text{headroom}} > \text{threshold}$: `UNDERUTILIZED` $\rightarrow$ scale active workers $N_{\text{workers}} \leftarrow N_{\text{workers}} + 1$.
   - $P_{\text{actual}} \ge P_{\text{limit}}$: `POWER_LIMITED` $\rightarrow$ throttle workers $N_{\text{workers}} \leftarrow N_{\text{workers}} - 1$.
   - $N_{\text{workers}} = N_{\text{max}}$ and $P_{\text{actual}} < P_{\text{limit}}$: `COMPUTE_LIMITED` (all execution units saturated).
   - Otherwise: `NORMAL`.
