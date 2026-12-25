# Real Hardware Power & Energy Telemetry Architecture

## 1. Physical Sensor Interface
Hardware telemetry is obtained directly from Intel Running Average Power Limit (RAPL) registers via Windows Performance Data Helper (PDH):
- Package Power / Energy: `\Energy Meter(rapl_package0_pkg)\Energy` ($MSR\_PKG\_ENERGY\_STATUS$, $1\text{ count} = 1\text{ pWh} = 3.6 \times 10^{-9}\text{ J}$)
- Core Power / Energy: `\Energy Meter(rapl_package0_pp0)\Energy` ($MSR\_PP0\_ENERGY\_STATUS$)
- High Resolution Timestamp: `QueryPerformanceCounter`

## 2. Non-Intrusive Sampling Protocol
1. Zero in-loop polling: Telemetry reads are strictly decoupled from SHA hot loops.
2. Query overhead: Evaluated at $<0.4\ \mu\text{s}$ per query, representing $<0.01\%$ total CPU consumption at 20 Hz sampling.
3. Separation of domains: RAPL Package Energy represents the total socket (cores, uncore, ring bus, memory controller). Core-domain (PP0) energy tracks execution units separately.
