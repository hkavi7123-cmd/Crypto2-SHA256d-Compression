#define _CRT_SECURE_NO_WARNINGS 1
#include "pfta_controller.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    PFTAController *ctrl;
    int worker_id;
    int core_id;
} WorkerContext;

static DWORD WINAPI pfta_worker_thread(LPVOID arg) {
    WorkerContext *ctx = (WorkerContext*)arg;
    PFTAController *ctrl = ctx->ctrl;
    int w_id = ctx->worker_id;
    int c_id = ctx->core_id;

    /* Pin worker to dedicated logical core */
    if (c_id >= 0) {
        DWORD_PTR mask = ((DWORD_PTR)1) << c_id;
        SetThreadAffinityMask(GetCurrentThread(), mask);
    }
    SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);

    while (!nonce_scheduler_is_stopped(&ctrl->scheduler)) {
        /* Check if controller has throttled this worker */
        if (InterlockedCompareExchange(&ctrl->worker_active_flags[w_id], 0, 0) == 0) {
            Sleep(2);
            continue;
        }

        uint32_t start_nonce = 0;
        uint32_t count = 0;
        if (!nonce_scheduler_next_range(&ctrl->scheduler, &start_nonce, &count)) {
            break;
        }

        /* Execute exact HCC batch kernel */
        hcc_sha256d_batch(ctrl->active_header76, start_nonce, count, NULL);

        InterlockedAdd(&ctrl->total_hashes_done, (LONG)count);
    }

    free(ctx);
    return 0;
}

bool pfta_controller_init(PFTAController *ctrl, const PFTAConfig *config) {
    if (!ctrl) return false;
    memset(ctrl, 0, sizeof(*ctrl));

    if (config) {
        ctrl->config = *config;
    } else {
        ctrl->config.p_budget_watts = 22.0;
        ctrl->config.safety_margin = 0.95;
        ctrl->config.initial_workers = 1;
        ctrl->config.max_workers = 4;
        ctrl->config.initial_batch_size = 65536;
        ctrl->config.enable_dynamic_control = true;
    }

    if (!cpu_topology_init(&ctrl->topology)) {
        return false;
    }

    if (!telemetry_init(&ctrl->telemetry)) {
        return false;
    }

    hcc_init();

    int max_workers = ctrl->config.max_workers;
    if (max_workers <= 0 || max_workers > ctrl->topology.total_logical_processors) {
        max_workers = ctrl->topology.total_logical_processors;
    }

    power_controller_init(
        &ctrl->power_ctrl,
        ctrl->config.p_budget_watts,
        ctrl->config.safety_margin,
        ctrl->config.initial_workers,
        max_workers,
        ctrl->config.initial_batch_size
    );

    /* Assign cores preferring Gracemont E-cores first (highest energy efficiency) */
    int assigned = 0;
    for (int i = 0; i < ctrl->topology.total_physical_cores && assigned < max_workers; ++i) {
        if (ctrl->topology.cores[i].type == CORE_TYPE_E_CORE) {
            ctrl->worker_core_ids[assigned++] = ctrl->topology.cores[i].logical_cpus[0];
        }
    }
    for (int i = 0; i < ctrl->topology.total_physical_cores && assigned < max_workers; ++i) {
        if (ctrl->topology.cores[i].type == CORE_TYPE_P_CORE) {
            ctrl->worker_core_ids[assigned++] = ctrl->topology.cores[i].logical_cpus[0];
        }
    }
    for (int i = 0; i < ctrl->topology.total_physical_cores && assigned < max_workers; ++i) {
        if (ctrl->topology.cores[i].thread_count > 1) {
            ctrl->worker_core_ids[assigned++] = ctrl->topology.cores[i].logical_cpus[1];
        }
    }

    ctrl->current_worker_count = assigned;
    ctrl->initialized = true;
    return true;
}

void pfta_controller_destroy(PFTAController *ctrl) {
    if (!ctrl || !ctrl->initialized) return;

    nonce_scheduler_stop(&ctrl->scheduler);

    for (int i = 0; i < ctrl->current_worker_count; ++i) {
        if (ctrl->worker_threads[i]) {
            WaitForSingleObject(ctrl->worker_threads[i], 2000);
            CloseHandle(ctrl->worker_threads[i]);
            ctrl->worker_threads[i] = NULL;
        }
    }

    telemetry_cleanup(&ctrl->telemetry);
    nonce_scheduler_destroy(&ctrl->scheduler);
    ctrl->initialized = false;
}

bool pfta_controller_run_workload(
    PFTAController *ctrl,
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t total_nonces,
    PFTARunResult *out_result
) {
    if (!ctrl || !ctrl->initialized || !header76 || !out_result) return false;
    memset(out_result, 0, sizeof(*out_result));

    ctrl->active_header76 = header76;
    ctrl->total_hashes_done = 0;

    nonce_scheduler_init(
        &ctrl->scheduler,
        start_nonce,
        total_nonces,
        ctrl->power_ctrl.current_batch_size
    );

    int active_workers = ctrl->power_ctrl.current_workers;
    for (int i = 0; i < ctrl->current_worker_count; ++i) {
        ctrl->worker_active_flags[i] = (i < active_workers) ? 1 : 0;
    }

    /* Spawn worker threads */
    for (int i = 0; i < ctrl->current_worker_count; ++i) {
        WorkerContext *ctx = (WorkerContext*)malloc(sizeof(WorkerContext));
        ctx->ctrl = ctrl;
        ctx->worker_id = i;
        ctx->core_id = ctrl->worker_core_ids[i];
        ctrl->worker_threads[i] = CreateThread(NULL, 0, pfta_worker_thread, ctx, 0, NULL);
    }

    /* Start Telemetry Interval */
    telemetry_start(&ctrl->telemetry);

    LONG prev_done = 0;
    LARGE_INTEGER freq, last_ctrl_time, now_time;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&last_ctrl_time);

    /* Controller Monitoring Loop (Periodic sampling outside SHA loop) */
    while (!nonce_scheduler_is_stopped(&ctrl->scheduler)) {
        Sleep(40);

        QueryPerformanceCounter(&now_time);
        double dt = (double)(now_time.QuadPart - last_ctrl_time.QuadPart) / (double)freq.QuadPart;

        if (dt >= 0.050 && ctrl->config.enable_dynamic_control) {
            TelemetrySample instant_sample;
            if (telemetry_sample_instant(&ctrl->telemetry, &instant_sample)) {
                LONG current_done = InterlockedCompareExchange(&ctrl->total_hashes_done, 0, 0);
                LONG delta_hashes = current_done - prev_done;
                prev_done = current_done;

                double inst_mhs = (dt > 0.0) ? ((double)delta_hashes / dt / 1e6) : 0.0;

                /* Controller Headroom & Adaptive Scaling */
                power_controller_update(
                    &ctrl->power_ctrl,
                    instant_sample.pkg_power_watts,
                    instant_sample.pp0_power_watts,
                    inst_mhs
                );

                /* Update Active Workers */
                int target_workers = ctrl->power_ctrl.current_workers;
                for (int i = 0; i < ctrl->current_worker_count; ++i) {
                    ctrl->worker_active_flags[i] = (i < target_workers) ? 1 : 0;
                }

                /* Update Batch Size */
                nonce_scheduler_set_chunk_size(
                    &ctrl->scheduler,
                    ctrl->power_ctrl.current_batch_size
                );
            }
            last_ctrl_time = now_time;
        }

        LONG current_done = InterlockedCompareExchange(&ctrl->total_hashes_done, 0, 0);
        if ((uint32_t)current_done >= total_nonces) {
            break;
        }
    }

    /* Stop scheduler and await thread termination */
    nonce_scheduler_stop(&ctrl->scheduler);
    for (int i = 0; i < ctrl->current_worker_count; ++i) {
        if (ctrl->worker_threads[i]) {
            WaitForSingleObject(ctrl->worker_threads[i], INFINITE);
            CloseHandle(ctrl->worker_threads[i]);
            ctrl->worker_threads[i] = NULL;
        }
    }

    /* Stop Telemetry Interval */
    TelemetrySample final_telemetry;
    telemetry_stop(&ctrl->telemetry, &final_telemetry);

    uint64_t total_hashes = (uint64_t)InterlockedCompareExchange(&ctrl->total_hashes_done, 0, 0);
    double elapsed = final_telemetry.elapsed_seconds;
    if (elapsed <= 0.0) elapsed = 1e-9;

    out_result->total_hashes_completed = total_hashes;
    out_result->elapsed_seconds = elapsed;
    out_result->hashrate_mhs = ((double)total_hashes / elapsed) / 1e6;
    out_result->package_power_watts = final_telemetry.pkg_power_watts;
    out_result->core_power_watts = final_telemetry.pp0_power_watts;
    out_result->package_energy_joules = final_telemetry.pkg_energy_joules;
    out_result->core_energy_joules = final_telemetry.pp0_energy_joules;
    out_result->joules_per_hash = (total_hashes > 0) ? (final_telemetry.pkg_energy_joules / (double)total_hashes) : 0.0;
    out_result->active_workers = ctrl->power_ctrl.current_workers;
    out_result->final_batch_size = ctrl->power_ctrl.current_batch_size;
    out_result->final_state = ctrl->power_ctrl.current_state;
    out_result->identified_bottleneck = ctrl->power_ctrl.identified_bottleneck;

    /* Exact Result Certification on Sample Vector */
    uint8_t sample_hdr[80];
    memcpy(sample_hdr, header76, 76);
    sample_hdr[76] = 0xAA; sample_hdr[77] = 0xBB; sample_hdr[78] = 0xCC; sample_hdr[79] = 0xDD;
    uint8_t hcc_dig[32], ref_dig[32];
    hcc_sha256d(sample_hdr, hcc_dig);
    ref_sha256d_header(sample_hdr, ref_dig);
    out_result->certification_passed = (memcmp(hcc_dig, ref_dig, 32) == 0);

    return true;
}

bool pfta_controller_run_timed(
    PFTAController *ctrl,
    const uint8_t header76[76],
    uint32_t start_nonce,
    double duration_seconds,
    PFTARunResult *out_result
) {
    /* Use 2^32 nonces as upper bound and time out via timer */
    uint32_t max_search = 0xFFFFFFFFU - start_nonce;
    if (!ctrl || !ctrl->initialized || !header76 || !out_result) return false;
    memset(out_result, 0, sizeof(*out_result));

    ctrl->active_header76 = header76;
    ctrl->total_hashes_done = 0;

    nonce_scheduler_init(
        &ctrl->scheduler,
        start_nonce,
        max_search,
        ctrl->power_ctrl.current_batch_size
    );

    int active_workers = ctrl->power_ctrl.current_workers;
    for (int i = 0; i < ctrl->current_worker_count; ++i) {
        ctrl->worker_active_flags[i] = (i < active_workers) ? 1 : 0;
    }

    for (int i = 0; i < ctrl->current_worker_count; ++i) {
        WorkerContext *ctx = (WorkerContext*)malloc(sizeof(WorkerContext));
        ctx->ctrl = ctrl;
        ctx->worker_id = i;
        ctx->core_id = ctrl->worker_core_ids[i];
        ctrl->worker_threads[i] = CreateThread(NULL, 0, pfta_worker_thread, ctx, 0, NULL);
    }

    telemetry_start(&ctrl->telemetry);

    LARGE_INTEGER freq, t_start, t_now, last_sample;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&t_start);
    last_sample = t_start;

    while (true) {
        Sleep(25);
        QueryPerformanceCounter(&t_now);
        double total_el = (double)(t_now.QuadPart - t_start.QuadPart) / (double)freq.QuadPart;
        if (total_el >= duration_seconds) {
            break;
        }

        double dt_sample = (double)(t_now.QuadPart - last_sample.QuadPart) / (double)freq.QuadPart;
        if (dt_sample >= 0.050 && ctrl->config.enable_dynamic_control) {
            TelemetrySample instant_sample;
            if (telemetry_sample_instant(&ctrl->telemetry, &instant_sample)) {
                LONG current_done = InterlockedCompareExchange(&ctrl->total_hashes_done, 0, 0);
                double inst_mhs = (total_el > 0.0) ? ((double)current_done / total_el / 1e6) : 0.0;

                power_controller_update(
                    &ctrl->power_ctrl,
                    instant_sample.pkg_power_watts,
                    instant_sample.pp0_power_watts,
                    inst_mhs
                );

                int target_workers = ctrl->power_ctrl.current_workers;
                for (int i = 0; i < ctrl->current_worker_count; ++i) {
                    ctrl->worker_active_flags[i] = (i < target_workers) ? 1 : 0;
                }
            }
            last_sample = t_now;
        }
    }

    nonce_scheduler_stop(&ctrl->scheduler);
    for (int i = 0; i < ctrl->current_worker_count; ++i) {
        if (ctrl->worker_threads[i]) {
            WaitForSingleObject(ctrl->worker_threads[i], INFINITE);
            CloseHandle(ctrl->worker_threads[i]);
            ctrl->worker_threads[i] = NULL;
        }
    }

    TelemetrySample final_telemetry;
    telemetry_stop(&ctrl->telemetry, &final_telemetry);

    uint64_t total_hashes = (uint64_t)InterlockedCompareExchange(&ctrl->total_hashes_done, 0, 0);
    double elapsed = final_telemetry.elapsed_seconds;
    if (elapsed <= 0.0) elapsed = 1e-9;

    out_result->total_hashes_completed = total_hashes;
    out_result->elapsed_seconds = elapsed;
    out_result->hashrate_mhs = ((double)total_hashes / elapsed) / 1e6;
    out_result->package_power_watts = final_telemetry.pkg_power_watts;
    out_result->core_power_watts = final_telemetry.pp0_power_watts;
    out_result->package_energy_joules = final_telemetry.pkg_energy_joules;
    out_result->core_energy_joules = final_telemetry.pp0_energy_joules;
    out_result->joules_per_hash = (total_hashes > 0) ? (final_telemetry.pkg_energy_joules / (double)total_hashes) : 0.0;
    out_result->active_workers = ctrl->power_ctrl.current_workers;
    out_result->final_batch_size = ctrl->power_ctrl.current_batch_size;
    out_result->final_state = ctrl->power_ctrl.current_state;
    out_result->identified_bottleneck = ctrl->power_ctrl.identified_bottleneck;

    uint8_t sample_hdr[80];
    memcpy(sample_hdr, header76, 76);
    sample_hdr[76] = 0xAA; sample_hdr[77] = 0xBB; sample_hdr[78] = 0xCC; sample_hdr[79] = 0xDD;
    uint8_t hcc_dig[32], ref_dig[32];
    hcc_sha256d(sample_hdr, hcc_dig);
    ref_sha256d_header(sample_hdr, ref_dig);
    out_result->certification_passed = (memcmp(hcc_dig, ref_dig, 32) == 0);

    return true;
}
