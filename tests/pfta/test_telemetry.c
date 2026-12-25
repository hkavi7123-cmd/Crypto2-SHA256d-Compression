#include <stdio.h>
#include <assert.h>
#include <windows.h>
#include "../../src/pfta/telemetry.h"

int main(void) {
    printf("--- Running test_telemetry ---\n");

    TelemetryEngine te;
    bool ok = telemetry_init(&te);
    if (!ok) {
        printf("  [WARN] PDH RAPL counters not available or access restricted. Skipping hardware query.\n");
        return 0;
    }
    printf("  [PASS] PDH RAPL query initialized (has_pkg=%s, has_pp0=%s)\n",
           te.has_pkg ? "YES" : "NO", te.has_pp0 ? "YES" : "NO");

    /* Test sampling interval */
    telemetry_start(&te);
    Sleep(100); /* 100ms interval */
    TelemetrySample sample;
    bool stop_ok = telemetry_stop(&te, &sample);
    assert(stop_ok);
    assert(sample.elapsed_seconds >= 0.08);
    printf("  [PASS] Sample elapsed: %.4f s, Pkg: %.2f W (%.4f J), PP0: %.2f W (%.4f J)\n",
           sample.elapsed_seconds, sample.pkg_power_watts, sample.pkg_energy_joules,
           sample.pp0_power_watts, sample.pp0_energy_joules);

    /* Test overhead measurement */
    double us_latency = telemetry_measure_overhead_us(&te, 200);
    printf("  [PASS] Telemetry sample query latency: %.3f microseconds\n", us_latency);

    telemetry_cleanup(&te);
    printf("ALL TELEMETRY TESTS PASSED\n");
    return 0;
}
