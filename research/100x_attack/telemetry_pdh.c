#define _CRT_SECURE_NO_WARNINGS 1
#include "telemetry_pdh.h"
#include <stdio.h>
#include <stdlib.h>
#include <math.h>

#pragma comment(lib, "pdh.lib")

typedef struct {
    TelemetryEngine *te;
    int interval_ms;
    double alpha;
} MonitorContext;

static DWORD WINAPI monitor_thread_func(LPVOID arg) {
    MonitorContext *ctx = (MonitorContext*)arg;
    TelemetryEngine *te = ctx->te;
    int interval_ms = ctx->interval_ms;
    double alpha = ctx->alpha;
    free(ctx);

    PDH_HQUERY hMonQuery;
    PDH_HCOUNTER hMonPkg, hMonPP0;
    if (PdhOpenQueryW(NULL, 0, &hMonQuery) != ERROR_SUCCESS) {
        return 1;
    }
    if (PdhAddEnglishCounterW(hMonQuery, L"\\Energy Meter(rapl_package0_pkg)\\Energy", 0, &hMonPkg) != ERROR_SUCCESS) {
        PdhCloseQuery(hMonQuery);
        return 1;
    }
    bool has_pp0 = (PdhAddEnglishCounterW(hMonQuery, L"\\Energy Meter(rapl_package0_pp0)\\Energy", 0, &hMonPP0) == ERROR_SUCCESS);

    PdhCollectQueryData(hMonQuery);

    LARGE_INTEGER freq, t_last, t_now;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&t_last);

    PDH_RAW_COUNTER raw_last_pkg, raw_now_pkg;
    PDH_RAW_COUNTER raw_last_pp0, raw_now_pp0;
    DWORD valType;

    PdhGetRawCounterValue(hMonPkg, &valType, &raw_last_pkg);
    if (has_pp0) PdhGetRawCounterValue(hMonPP0, &valType, &raw_last_pp0);

    bool first_sample = true;

    while (InterlockedCompareExchange(&te->monitor_running, 1, 1) == 1) {
        Sleep(interval_ms);
        if (InterlockedCompareExchange(&te->monitor_running, 1, 1) == 0) break;

        QueryPerformanceCounter(&t_now);
        PdhCollectQueryData(hMonQuery);
        PdhGetRawCounterValue(hMonPkg, &valType, &raw_now_pkg);
        if (has_pp0) PdhGetRawCounterValue(hMonPP0, &valType, &raw_now_pp0);

        double dt = (double)(t_now.QuadPart - t_last.QuadPart) / (double)freq.QuadPart;
        if (dt > 0.001) {
            int64_t d_pkg = raw_now_pkg.FirstValue - raw_last_pkg.FirstValue;
            if (d_pkg < 0) d_pkg += ((int64_t)1 << 63);
            double pkg_joules = (double)d_pkg * RAPL_UNIT_JOULES;
            double pkg_watts = pkg_joules / dt;

            double pp0_watts = 0.0;
            if (has_pp0) {
                int64_t d_pp0 = raw_now_pp0.FirstValue - raw_last_pp0.FirstValue;
                if (d_pp0 < 0) d_pp0 += ((int64_t)1 << 63);
                pp0_watts = ((double)d_pp0 * RAPL_UNIT_JOULES) / dt;
            }

            EnterCriticalSection(&te->cs_monitor);
            te->latest_pkg_power = pkg_watts;
            te->latest_pp0_power = pp0_watts;
            if (first_sample) {
                te->latest_ema_pkg_power = pkg_watts;
                te->latest_ema_pp0_power = pp0_watts;
                first_sample = false;
            } else {
                te->latest_ema_pkg_power = alpha * pkg_watts + (1.0 - alpha) * te->latest_ema_pkg_power;
                te->latest_ema_pp0_power = alpha * pp0_watts + (1.0 - alpha) * te->latest_ema_pp0_power;
            }
            LeaveCriticalSection(&te->cs_monitor);
        }

        t_last = t_now;
        raw_last_pkg = raw_now_pkg;
        if (has_pp0) raw_last_pp0 = raw_now_pp0;
    }

    PdhCloseQuery(hMonQuery);
    return 0;
}

bool telemetry_pdh_init(TelemetryEngine *te) {
    if (!te) return false;
    memset(te, 0, sizeof(*te));
    InitializeCriticalSection(&te->cs_monitor);

    QueryPerformanceFrequency(&te->freq);

    if (PdhOpenQueryW(NULL, 0, &te->hQuery) != ERROR_SUCCESS) {
        return false;
    }

    if (PdhAddEnglishCounterW(te->hQuery, L"\\Energy Meter(rapl_package0_pkg)\\Energy", 0, &te->hCounterPkg) != ERROR_SUCCESS) {
        PdhCloseQuery(te->hQuery);
        return false;
    }

    te->has_pp0 = (PdhAddEnglishCounterW(te->hQuery, L"\\Energy Meter(rapl_package0_pp0)\\Energy", 0, &te->hCounterPP0) == ERROR_SUCCESS);
    te->has_pp1 = (PdhAddEnglishCounterW(te->hQuery, L"\\Energy Meter(rapl_package0_pp1)\\Energy", 0, &te->hCounterPP1) == ERROR_SUCCESS);

    PdhCollectQueryData(te->hQuery);
    te->initialized = true;
    return true;
}

void telemetry_pdh_start(TelemetryEngine *te) {
    if (!te || !te->initialized) return;

    DWORD valType;
    PdhCollectQueryData(te->hQuery);
    PdhGetRawCounterValue(te->hCounterPkg, &valType, &te->raw_start_pkg);
    if (te->has_pp0) PdhGetRawCounterValue(te->hCounterPP0, &valType, &te->raw_start_pp0);
    if (te->has_pp1) PdhGetRawCounterValue(te->hCounterPP1, &valType, &te->raw_start_pp1);

    QueryPerformanceCounter(&te->start_time);
}

void telemetry_pdh_stop(TelemetryEngine *te, TelemetryResult *result) {
    if (!te || !te->initialized || !result) return;
    memset(result, 0, sizeof(*result));

    QueryPerformanceCounter(&te->stop_time);

    DWORD valType;
    PdhCollectQueryData(te->hQuery);
    PdhGetRawCounterValue(te->hCounterPkg, &valType, &te->raw_stop_pkg);
    if (te->has_pp0) PdhGetRawCounterValue(te->hCounterPP0, &valType, &te->raw_stop_pp0);
    if (te->has_pp1) PdhGetRawCounterValue(te->hCounterPP1, &valType, &te->raw_stop_pp1);

    double elapsed = (double)(te->stop_time.QuadPart - te->start_time.QuadPart) / (double)te->freq.QuadPart;
    if (elapsed <= 0.0) elapsed = 1e-9;
    result->elapsed_seconds = elapsed;

    int64_t d_pkg = te->raw_stop_pkg.FirstValue - te->raw_start_pkg.FirstValue;
    if (d_pkg < 0) d_pkg += ((int64_t)1 << 63);
    result->pkg_raw_delta = (uint64_t)d_pkg;
    result->pkg_energy_joules = (double)d_pkg * RAPL_UNIT_JOULES;
    result->pkg_power_watts = result->pkg_energy_joules / elapsed;

    if (te->has_pp0) {
        int64_t d_pp0 = te->raw_stop_pp0.FirstValue - te->raw_start_pp0.FirstValue;
        if (d_pp0 < 0) d_pp0 += ((int64_t)1 << 63);
        result->pp0_raw_delta = (uint64_t)d_pp0;
        result->pp0_energy_joules = (double)d_pp0 * RAPL_UNIT_JOULES;
        result->pp0_power_watts = result->pp0_energy_joules / elapsed;
    }

    if (te->has_pp1) {
        int64_t d_pp1 = te->raw_stop_pp1.FirstValue - te->raw_start_pp1.FirstValue;
        if (d_pp1 < 0) d_pp1 += ((int64_t)1 << 63);
        result->pp1_energy_joules = (double)d_pp1 * RAPL_UNIT_JOULES;
        result->pp1_power_watts = result->pp1_energy_joules / elapsed;
    }
}

bool telemetry_pdh_start_monitoring(TelemetryEngine *te, int interval_ms, double ema_alpha) {
    if (!te || !te->initialized) return false;
    if (te->monitor_running) return true;

    te->monitor_running = 1;
    MonitorContext *ctx = (MonitorContext*)malloc(sizeof(MonitorContext));
    ctx->te = te;
    ctx->interval_ms = (interval_ms > 10) ? interval_ms : 50;
    ctx->alpha = (ema_alpha > 0.0 && ema_alpha <= 1.0) ? ema_alpha : 0.3;

    te->hMonitorThread = CreateThread(NULL, 0, monitor_thread_func, ctx, 0, NULL);
    if (!te->hMonitorThread) {
        te->monitor_running = 0;
        free(ctx);
        return false;
    }
    return true;
}

void telemetry_pdh_stop_monitoring(TelemetryEngine *te) {
    if (!te || !te->initialized) return;
    if (te->monitor_running) {
        InterlockedExchange(&te->monitor_running, 0);
        if (te->hMonitorThread) {
            WaitForSingleObject(te->hMonitorThread, 2000);
            CloseHandle(te->hMonitorThread);
            te->hMonitorThread = NULL;
        }
    }
}

void telemetry_pdh_get_latest(TelemetryEngine *te, double *out_pkg_w, double *out_pp0_w, double *out_ema_pkg_w) {
    if (!te) return;
    EnterCriticalSection(&te->cs_monitor);
    if (out_pkg_w) *out_pkg_w = te->latest_pkg_power;
    if (out_pp0_w) *out_pp0_w = te->latest_pp0_power;
    if (out_ema_pkg_w) *out_ema_pkg_w = te->latest_ema_pkg_power;
    LeaveCriticalSection(&te->cs_monitor);
}

double telemetry_pdh_measure_overhead_us(TelemetryEngine *te, int iterations) {
    if (!te || !te->initialized || iterations <= 0) return 0.0;

    DWORD valType;
    PDH_RAW_COUNTER dummy;
    LARGE_INTEGER t0, t1;

    QueryPerformanceCounter(&t0);
    for (int i = 0; i < iterations; ++i) {
        PdhCollectQueryData(te->hQuery);
        PdhGetRawCounterValue(te->hCounterPkg, &valType, &dummy);
    }
    QueryPerformanceCounter(&t1);

    double total_sec = (double)(t1.QuadPart - t0.QuadPart) / (double)te->freq.QuadPart;
    double us_per_query = (total_sec / (double)iterations) * 1e6;
    return us_per_query;
}

void telemetry_pdh_cleanup(TelemetryEngine *te) {
    if (!te) return;
    telemetry_pdh_stop_monitoring(te);
    if (te->hQuery) {
        PdhCloseQuery(te->hQuery);
        te->hQuery = NULL;
    }
    DeleteCriticalSection(&te->cs_monitor);
    te->initialized = false;
}
