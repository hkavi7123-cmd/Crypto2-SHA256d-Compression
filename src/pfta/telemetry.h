#ifndef TELEMETRY_H
#define TELEMETRY_H

#include <stdint.h>
#include <stdbool.h>
#include <windows.h>
#include <pdh.h>

#ifdef __cplusplus
extern "C" {
#endif

#define TELEMETRY_RAPL_JOULE_UNIT 3.6e-9 /* 1 pWh = 3.6e-9 Joules */

typedef struct {
    double elapsed_seconds;
    int64_t raw_pkg_delta;
    int64_t raw_pp0_delta;
    double pkg_energy_joules;
    double pp0_energy_joules;
    double pkg_power_watts;
    double pp0_power_watts;
    bool valid;
} TelemetrySample;

typedef struct {
    PDH_HQUERY hQuery;
    PDH_HCOUNTER hCounterPkg;
    PDH_HCOUNTER hCounterPP0;
    bool has_pkg;
    bool has_pp0;
    bool initialized;
    
    LARGE_INTEGER perf_freq;
    LARGE_INTEGER sample_t0;
    PDH_RAW_COUNTER sample_raw_pkg0;
    PDH_RAW_COUNTER sample_raw_pp0_0;
} TelemetryEngine;

/* Initialize hardware telemetry via Windows PDH */
bool telemetry_init(TelemetryEngine *te);

/* Close PDH query handles */
void telemetry_cleanup(TelemetryEngine *te);

/* Start an active measurement interval */
bool telemetry_start(TelemetryEngine *te);

/* Stop measurement interval and populate sample */
bool telemetry_stop(TelemetryEngine *te, TelemetrySample *sample);

/* Instantaneous sample without resetting start baseline */
bool telemetry_sample_instant(TelemetryEngine *te, TelemetrySample *sample);

/*
 * Measures telemetry query overhead in microseconds per sample call.
 * Quantifies whether telemetry polling imposes measurable CPU tax.
 */
double telemetry_measure_overhead_us(TelemetryEngine *te, int iterations);

#ifdef __cplusplus
}
#endif

#endif /* TELEMETRY_H */
