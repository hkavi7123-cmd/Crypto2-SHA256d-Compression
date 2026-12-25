# PFTA Benchmark Methodology

## 1. Interleaved Trial Protocol
To eliminate thermal drift, background OS interference, and frequency throttling bias:
$$\text{Trial Sequence: } B_0, P_0, B_1, P_1, B_2, P_2, \dots, B_{N-1}, P_{N-1}$$
where $B_i$ represents Baseline and $P_i$ represents PFTA.

## 2. Metric Reporting
For every trial:
- Total Nonces ($N$)
- Elapsed Execution Time ($t$)
- Hashrate ($H = N / t$)
- Package Energy ($E_{\text{pkg}}$)
- Package Power ($P_{\text{pkg}} = E_{\text{pkg}} / t$)
- Core Energy ($E_{\text{pp0}}$)
- Core Power ($P_{\text{pp0}} = E_{\text{pp0}} / t$)
- Energy per Hash ($J / \text{hash} = E_{\text{pkg}} / N$)

## 3. Metrics Formulation
- Energy Compression Factor: $K_E = E_{\text{baseline}} / E_{\text{PFTA}}$
- Throughput Factor: $K_H = H_{\text{PFTA}} / H_{\text{baseline}}$
- Power-Normalized Throughput Factor: $(H_{\text{PFTA}} / P_{\text{PFTA}}) / (H_{\text{baseline}} / P_{\text{baseline}})$
- Energy-to-Throughput Conversion Efficiency: $\eta = K_H / K_E$
