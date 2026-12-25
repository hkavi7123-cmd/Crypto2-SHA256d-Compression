#ifndef TELEMETRY_PDH_H
#define TELEMETRY_PDH_H

#include <windows.h>
#include <pdh.h>
#include <pdhmsg.h>
#include <stdint.h>
#include <stdbool.h>

#define RAPL_UNIT_JOULES 3.6e-9  /* 1 count = 1 pWh = 3.6e-9 Joules */

typedef struct {
    double elapsed_seconds;
    double pkg_energy_joules;
    double pp0_energy_joules;
    double pp1_energy_joules;
    double pkg_power_watts;
    double pp0_power_watts;
    double pp1_power_watts;
    uint64_t pkg_raw_delta;
    uint64_t pp0_raw_delta;
} TelemetryResult;

typedef struct {
    PDH_HQUERY hQuery;
    PDH_HCOUNTER hCounterPkg;
    PDH_HCOUNTER hCounterPP0;
    PDH_HCOUNTER hCounterPP1;
    bool has_pp0;
    bool has_pp1;
    bool initialized;

    /* Timing */
    LARGE_INTEGER freq;
    LARGE_INTEGER start_time;
    LARGE_INTEGER stop_time;

    /* Raw counter baselines */
    PDH_RAW_COUNTER raw_start_pkg;
    PDH_RAW_COUNTER raw_start_pp0;
    PDH_RAW_COUNTER raw_start_pp1;
    PDH_RAW_COUNTER raw_stop_pkg;
    PDH_RAW_COUNTER raw_stop_pp0;
    PDH_RAW_COUNTER raw_stop_pp1;

    /* Background monitoring state */
    volatile LONG monitor_running;
    HANDLE hMonitorThread;
    double latest_pkg_power;
    double latest_pp0_power;
    double latest_ema_pkg_power;
    double latest_ema_pp0_power;
    CRITICAL_SECTION cs_monitor;
} TelemetryEngine;

/* Initialize PDH query and locate RAPL MSR counters */
bool telemetry_pdh_init(TelemetryEngine *te);

/* Two-phase minimal telemetry start (zero in-loop overhead) */
void telemetry_pdh_start(TelemetryEngine *te);

/* Two-phase minimal telemetry stop and calculate exact deltas */
void telemetry_pdh_stop(TelemetryEngine *te, TelemetryResult *result);

/* Start background asynchronous monitoring thread (samples at interval_ms) */
bool telemetry_pdh_start_monitoring(TelemetryEngine *te, int interval_ms, double ema_alpha);

/* Stop background asynchronous monitoring thread */
void telemetry_pdh_stop_monitoring(TelemetryEngine *te);

/* Get latest instantaneous and EMA-smoothed power samples */
void telemetry_pdh_get_latest(TelemetryEngine *te, double *out_pkg_w, double *out_pp0_w, double *out_ema_pkg_w);

/* Measure microsecond latency of single PDH sample query over N iterations */
double telemetry_pdh_measure_overhead_us(TelemetryEngine *te, int iterations);

/* Clean up PDH handles and queries */
void telemetry_pdh_cleanup(TelemetryEngine *te);

#endif /* TELEMETRY_PDH_H */
