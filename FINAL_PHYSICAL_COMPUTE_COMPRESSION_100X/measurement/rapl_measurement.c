/*
 * INTEL HARDWARE RAPL ENERGY & TELEMETRY MEASUREMENT MODULE
 * Platform: Windows 11 x64, 12th Gen Intel Core i5-12450HX
 * Exposes package, PP0 (core), PP1 (uncore/GT), and DRAM energy via Windows PDH.
 */

#define _CRT_SECURE_NO_WARNINGS 1
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <pdh.h>
#include <pdhmsg.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>

#pragma comment(lib, "pdh.lib")

#define RAPL_ENERGY_UNIT_JOULES 3.6e-9 /* 1 pico-Watt-hour = 3.6e-9 Joules */

typedef struct {
    uint64_t timestamp_qpc;
    uint64_t rdtsc_cycles;
    int64_t pkg_energy_raw;
    int64_t pp0_energy_raw;
    int64_t pp1_energy_raw;
    int64_t dram_energy_raw;
    double actual_freq_mhz;
    double temperature_c;
    int throttle_reason;
} RaplTelemetrySample;

typedef struct {
    double elapsed_seconds;
    uint64_t rdtsc_cycles;
    double pkg_joules;
    double pp0_joules;
    double pp1_joules;
    double dram_joules;
    double uncore_joules; /* pkg_joules - pp0_joules */
    double pkg_watts;
    double pp0_watts;
    double uncore_watts;
    double avg_freq_mhz;
    double max_temp_c;
    int throttle_flags;
} RaplTelemetryDelta;

typedef struct {
    PDH_HQUERY hQuery;
    PDH_HCOUNTER hCounterPkg;
    PDH_HCOUNTER hCounterPP0;
    PDH_HCOUNTER hCounterPP1;
    PDH_HCOUNTER hCounterDram;
    PDH_HCOUNTER hCounterFreq;
    PDH_HCOUNTER hCounterTemp;
    PDH_HCOUNTER hCounterThrottle;
    LARGE_INTEGER qpc_freq;
    bool initialized;
} RaplSession;

static RaplSession g_rapl = {0};

__declspec(dllexport) bool rapl_init_session(void) {
    if (g_rapl.initialized) return true;

    QueryPerformanceFrequency(&g_rapl.qpc_freq);

    if (PdhOpenQueryW(NULL, 0, &g_rapl.hQuery) != ERROR_SUCCESS) {
        return false;
    }

    /* Add Energy counters */
    PdhAddEnglishCounterW(g_rapl.hQuery, L"\\Energy Meter(rapl_package0_pkg)\\Energy", 0, &g_rapl.hCounterPkg);
    PdhAddEnglishCounterW(g_rapl.hQuery, L"\\Energy Meter(rapl_package0_pp0)\\Energy", 0, &g_rapl.hCounterPP0);
    PdhAddEnglishCounterW(g_rapl.hQuery, L"\\Energy Meter(rapl_package0_pp1)\\Energy", 0, &g_rapl.hCounterPP1);
    PdhAddEnglishCounterW(g_rapl.hQuery, L"\\Energy Meter(rapl_package0_dram)\\Energy", 0, &g_rapl.hCounterDram);

    /* Telemetry counters */
    PdhAddEnglishCounterW(g_rapl.hQuery, L"\\Processor Information(_Total)\\Actual Frequency", 0, &g_rapl.hCounterFreq);
    PdhAddEnglishCounterW(g_rapl.hQuery, L"\\Thermal Zone Information(\\_TZ.TZ00)\\Temperature", 0, &g_rapl.hCounterTemp);
    PdhAddEnglishCounterW(g_rapl.hQuery, L"\\Thermal Zone Information(\\_TZ.TZ00)\\Throttle Reasons", 0, &g_rapl.hCounterThrottle);

    /* Initial collection to prime PDH */
    PdhCollectQueryData(g_rapl.hQuery);
    g_rapl.initialized = true;
    return true;
}

__declspec(dllexport) void rapl_sample(RaplTelemetrySample *sample) {
    if (!g_rapl.initialized) {
        memset(sample, 0, sizeof(*sample));
        return;
    }

    PdhCollectQueryData(g_rapl.hQuery);

    LARGE_INTEGER qpc;
    QueryPerformanceCounter(&qpc);
    sample->timestamp_qpc = (uint64_t)qpc.QuadPart;
    sample->rdtsc_cycles = __rdtsc();

    DWORD type;
    PDH_RAW_COUNTER raw;

    if (g_rapl.hCounterPkg && PdhGetRawCounterValue(g_rapl.hCounterPkg, &type, &raw) == ERROR_SUCCESS) {
        sample->pkg_energy_raw = raw.FirstValue;
    } else {
        sample->pkg_energy_raw = 0;
    }

    if (g_rapl.hCounterPP0 && PdhGetRawCounterValue(g_rapl.hCounterPP0, &type, &raw) == ERROR_SUCCESS) {
        sample->pp0_energy_raw = raw.FirstValue;
    } else {
        sample->pp0_energy_raw = 0;
    }

    if (g_rapl.hCounterPP1 && PdhGetRawCounterValue(g_rapl.hCounterPP1, &type, &raw) == ERROR_SUCCESS) {
        sample->pp1_energy_raw = raw.FirstValue;
    } else {
        sample->pp1_energy_raw = 0;
    }

    if (g_rapl.hCounterDram && PdhGetRawCounterValue(g_rapl.hCounterDram, &type, &raw) == ERROR_SUCCESS) {
        sample->dram_energy_raw = raw.FirstValue;
    } else {
        sample->dram_energy_raw = 0;
    }

    PDH_FMT_COUNTERVALUE fmt;
    if (g_rapl.hCounterFreq && PdhGetFormattedCounterValue(g_rapl.hCounterFreq, PDH_FMT_DOUBLE, NULL, &fmt) == ERROR_SUCCESS) {
        sample->actual_freq_mhz = fmt.doubleValue;
    } else {
        sample->actual_freq_mhz = 0.0;
    }

    if (g_rapl.hCounterTemp && PdhGetFormattedCounterValue(g_rapl.hCounterTemp, PDH_FMT_DOUBLE, NULL, &fmt) == ERROR_SUCCESS) {
        /* Thermal Zone reporting in Kelvin */
        sample->temperature_c = fmt.doubleValue > 200.0 ? fmt.doubleValue - 273.15 : fmt.doubleValue;
    } else {
        sample->temperature_c = 0.0;
    }

    if (g_rapl.hCounterThrottle && PdhGetFormattedCounterValue(g_rapl.hCounterThrottle, PDH_FMT_LONG, NULL, &fmt) == ERROR_SUCCESS) {
        sample->throttle_reason = (int)fmt.longValue;
    } else {
        sample->throttle_reason = 0;
    }
}

__declspec(dllexport) void rapl_delta(
    const RaplTelemetrySample *start,
    const RaplTelemetrySample *end,
    RaplTelemetryDelta *delta
) {
    double elapsed = (double)(end->timestamp_qpc - start->timestamp_qpc) / (double)g_rapl.qpc_freq.QuadPart;
    delta->elapsed_seconds = elapsed > 0 ? elapsed : 1e-9;
    delta->rdtsc_cycles = end->rdtsc_cycles - start->rdtsc_cycles;

    int64_t d_pkg = end->pkg_energy_raw - start->pkg_energy_raw;
    if (d_pkg < 0) d_pkg += ((int64_t)1 << 63);

    int64_t d_pp0 = end->pp0_energy_raw - start->pp0_energy_raw;
    if (d_pp0 < 0) d_pp0 += ((int64_t)1 << 63);

    int64_t d_pp1 = end->pp1_energy_raw - start->pp1_energy_raw;
    if (d_pp1 < 0) d_pp1 += ((int64_t)1 << 63);

    int64_t d_dram = end->dram_energy_raw - start->dram_energy_raw;
    if (d_dram < 0) d_dram += ((int64_t)1 << 63);

    delta->pkg_joules = (double)d_pkg * RAPL_ENERGY_UNIT_JOULES;
    delta->pp0_joules = (double)d_pp0 * RAPL_ENERGY_UNIT_JOULES;
    delta->pp1_joules = (double)d_pp1 * RAPL_ENERGY_UNIT_JOULES;
    delta->dram_joules = (double)d_dram * RAPL_ENERGY_UNIT_JOULES;

    delta->uncore_joules = delta->pkg_joules - delta->pp0_joules;
    if (delta->uncore_joules < 0) delta->uncore_joules = 0.0;

    delta->pkg_watts = delta->pkg_joules / delta->elapsed_seconds;
    delta->pp0_watts = delta->pp0_joules / delta->elapsed_seconds;
    delta->uncore_watts = delta->uncore_joules / delta->elapsed_seconds;

    delta->avg_freq_mhz = (start->actual_freq_mhz + end->actual_freq_mhz) / 2.0;
    delta->max_temp_c = end->temperature_c > start->temperature_c ? end->temperature_c : start->temperature_c;
    delta->throttle_flags = start->throttle_reason | end->throttle_reason;
}

__declspec(dllexport) void rapl_close_session(void) {
    if (g_rapl.initialized && g_rapl.hQuery) {
        PdhCloseQuery(g_rapl.hQuery);
        memset(&g_rapl, 0, sizeof(g_rapl));
    }
}
