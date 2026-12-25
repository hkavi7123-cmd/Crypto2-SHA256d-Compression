#define _CRT_SECURE_NO_WARNINGS 1
#include "telemetry.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#pragma comment(lib, "pdh.lib")

bool telemetry_init(TelemetryEngine *te) {
    if (!te) return false;
    memset(te, 0, sizeof(*te));

    QueryPerformanceFrequency(&te->perf_freq);

    if (PdhOpenQueryW(NULL, 0, &te->hQuery) != ERROR_SUCCESS) {
        return false;
    }

    /* Package RAPL counter */
    if (PdhAddEnglishCounterW(te->hQuery, L"\\Energy Meter(rapl_package0_pkg)\\Energy", 0, &te->hCounterPkg) == ERROR_SUCCESS) {
        te->has_pkg = true;
    }

    /* Core PP0 RAPL counter */
    if (PdhAddEnglishCounterW(te->hQuery, L"\\Energy Meter(rapl_package0_pp0)\\Energy", 0, &te->hCounterPP0) == ERROR_SUCCESS) {
        te->has_pp0 = true;
    }

    if (!te->has_pkg) {
        PdhCloseQuery(te->hQuery);
        te->hQuery = NULL;
        return false;
    }

    /* Initial query collection */
    PdhCollectQueryData(te->hQuery);
    te->initialized = true;
    return true;
}

void telemetry_cleanup(TelemetryEngine *te) {
    if (te && te->hQuery) {
        PdhCloseQuery(te->hQuery);
        te->hQuery = NULL;
        te->initialized = false;
    }
}

bool telemetry_start(TelemetryEngine *te) {
    if (!te || !te->initialized) return false;

    PdhCollectQueryData(te->hQuery);
    DWORD valType;
    if (te->has_pkg) {
        PdhGetRawCounterValue(te->hCounterPkg, &valType, &te->sample_raw_pkg0);
    }
    if (te->has_pp0) {
        PdhGetRawCounterValue(te->hCounterPP0, &valType, &te->sample_raw_pp0_0);
    }
    QueryPerformanceCounter(&te->sample_t0);
    return true;
}

bool telemetry_stop(TelemetryEngine *te, TelemetrySample *sample) {
    if (!te || !te->initialized || !sample) return false;

    LARGE_INTEGER t1;
    QueryPerformanceCounter(&t1);

    PdhCollectQueryData(te->hQuery);

    DWORD valType;
    PDH_RAW_COUNTER raw_pkg1, raw_pp0_1;
    memset(&raw_pkg1, 0, sizeof(raw_pkg1));
    memset(&raw_pp0_1, 0, sizeof(raw_pp0_1));

    if (te->has_pkg) {
        PdhGetRawCounterValue(te->hCounterPkg, &valType, &raw_pkg1);
    }
    if (te->has_pp0) {
        PdhGetRawCounterValue(te->hCounterPP0, &valType, &raw_pp0_1);
    }

    double elapsed = (double)(t1.QuadPart - te->sample_t0.QuadPart) / (double)te->perf_freq.QuadPart;
    if (elapsed <= 0.0) elapsed = 1e-9;

    int64_t pkg_delta = 0;
    if (te->has_pkg) {
        pkg_delta = raw_pkg1.FirstValue - te->sample_raw_pkg0.FirstValue;
        if (pkg_delta < 0) pkg_delta += ((int64_t)1 << 63);
    }

    int64_t pp0_delta = 0;
    if (te->has_pp0) {
        pp0_delta = raw_pp0_1.FirstValue - te->sample_raw_pp0_0.FirstValue;
        if (pp0_delta < 0) pp0_delta += ((int64_t)1 << 63);
    }

    sample->elapsed_seconds = elapsed;
    sample->raw_pkg_delta = pkg_delta;
    sample->raw_pp0_delta = pp0_delta;
    sample->pkg_energy_joules = (double)pkg_delta * TELEMETRY_RAPL_JOULE_UNIT;
    sample->pp0_energy_joules = (double)pp0_delta * TELEMETRY_RAPL_JOULE_UNIT;
    sample->pkg_power_watts = sample->pkg_energy_joules / elapsed;
    sample->pp0_power_watts = sample->pp0_energy_joules / elapsed;
    sample->valid = (te->has_pkg && sample->pkg_power_watts >= 0.0);

    return true;
}

bool telemetry_sample_instant(TelemetryEngine *te, TelemetrySample *sample) {
    return telemetry_stop(te, sample);
}

double telemetry_measure_overhead_us(TelemetryEngine *te, int iterations) {
    if (!te || !te->initialized || iterations <= 0) return 0.0;

    LARGE_INTEGER t0, t1;
    PDH_RAW_COUNTER dummy;
    DWORD valType;

    QueryPerformanceCounter(&t0);
    for (int i = 0; i < iterations; ++i) {
        PdhCollectQueryData(te->hQuery);
        if (te->has_pkg) {
            PdhGetRawCounterValue(te->hCounterPkg, &valType, &dummy);
        }
    }
    QueryPerformanceCounter(&t1);

    double total_sec = (double)(t1.QuadPart - t0.QuadPart) / (double)te->perf_freq.QuadPart;
    return (total_sec / (double)iterations) * 1e6;
}
