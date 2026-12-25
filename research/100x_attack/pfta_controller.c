#define _CRT_SECURE_NO_WARNINGS 1
#include "pfta_controller.h"
#include "oracle_validator.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define FROZEN_BASELINE_JOULES 1.405988e-5
#define TARGET_100X_JOULES     1.405988e-7

/* Static Worker Params for Mode 0 / Mode 1 */
typedef struct {
    WorkerKernelFunc kernel_fn;
    const uint32_t *midstate;
    uint32_t W0, W1, W2;
    uint32_t start_nonce;
    uint32_t count;
    int core_id;
    int thread_priority;
} DirectThreadParam;

static DWORD WINAPI direct_worker_thread(LPVOID arg) {
    DirectThreadParam *p = (DirectThreadParam*)arg;
    if (p->core_id >= 0) {
        DWORD_PTR mask = ((DWORD_PTR)1) << p->core_id;
        SetThreadAffinityMask(GetCurrentThread(), mask);
    }
    SetThreadPriority(GetCurrentThread(), p->thread_priority);

    p->kernel_fn(p->midstate, p->W0, p->W1, p->W2, p->start_nonce, p->count, NULL);
    return 0;
}

static void precompute_midstate_block(const uint8_t header64[64], uint32_t midstate[8]) {
    uint8_t dig[32];
    /* Use canonical oracle to safely precompute midstate */
    ref_oracle_sha256(header64, 64, dig);
    /* But midstate is state after first 64-byte block before final padding;
       let's use the standard SHA-256 initial state + transform */
    uint32_t state[8] = {
        0x6a09e667U, 0xbb67ae85U, 0x3c6ef372U, 0xa54ff53aU,
        0x510e527fU, 0x9b05688cU, 0x1f83d9abU, 0x5be0cd19U
    };
    /* We can call ref_oracle_sha256 on 64 bytes - wait, single block transforms */
    /* Let's compute via standard block transform */
    extern void ref_oracle_sha256(const uint8_t *data, size_t len, uint8_t digest[32]);
    /* Or replicate the 64-byte block transform */
    static const uint32_t K256[64] = {
        0x428a2f98U, 0x71374491U, 0xb5c0fbcfU, 0xe9b5dba5U,
        0x3956c25bU, 0x59f111f1U, 0x923f82a4U, 0xab1c5ed5U,
        0xd807aa98U, 0x12835b01U, 0x243185beU, 0x550c7dc3U,
        0x72be5d74U, 0x80deb1feU, 0x9bdc06a7U, 0xc19bf174U,
        0xe49b69c1U, 0xefbe4786U, 0x0fc19dc6U, 0x240ca1ccU,
        0x2de92c6fU, 0x4a7484aaU, 0x5cb0a9dcU, 0x76f988daU,
        0x983e5152U, 0xa831c66dU, 0xb00327c8U, 0xbf597fc7U,
        0xc6e00bf3U, 0xd5a79147U, 0x06ca6351U, 0x14292967U,
        0x27b70a85U, 0x2e1b2138U, 0x4d2c6dfcU, 0x53380d13U,
        0x650a7354U, 0x766a0abbU, 0x81c2c92eU, 0x92722c85U,
        0xa2bfe8a1U, 0xa81a664bU, 0xc24b8b70U, 0xc76c51a3U,
        0xd192e819U, 0xd6990624U, 0xf40e3585U, 0x106aa070U,
        0x19a4c116U, 0x1e376c08U, 0x2748774cU, 0x34b0bcb5U,
        0x391c0cb3U, 0x4ed8aa4aU, 0x5b9cca4fU, 0x682e6ff3U,
        0x748f82eeU, 0x78a5636fU, 0x84c87814U, 0x8cc70208U,
        0x90befffaU, 0xa4506cebU, 0xbef9a3f7U, 0xc67178f2U
    };
    #define ROTR32(x, n) (((x) >> (n)) | ((x) << (32 - (n))))
    #define CH32(x, y, z) (((x) & (y)) ^ (~(x) & (z)))
    #define MAJ32(x, y, z) (((x) & (y)) ^ ((x) & (z)) ^ ((y) & (z)))
    #define EP0_32(x) (ROTR32(x, 2) ^ ROTR32(x, 13) ^ ROTR32(x, 22))
    #define EP1_32(x) (ROTR32(x, 6) ^ ROTR32(x, 11) ^ ROTR32(x, 25))
    #define SIG0_32(x) (ROTR32(x, 7) ^ ROTR32(x, 18) ^ ((x) >> 3))
    #define SIG1_32(x) (ROTR32(x, 17) ^ ROTR32(x, 19) ^ ((x) >> 10))

    uint32_t W[64];
    for (int i = 0; i < 16; ++i) {
        W[i] = ((uint32_t)header64[4 * i] << 24) |
               ((uint32_t)header64[4 * i + 1] << 16) |
               ((uint32_t)header64[4 * i + 2] << 8) |
               ((uint32_t)header64[4 * i + 3]);
    }
    for (int i = 16; i < 64; ++i) {
        W[i] = SIG1_32(W[i - 2]) + W[i - 7] + SIG0_32(W[i - 15]) + W[i - 16];
    }
    uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
    uint32_t e = state[4], f = state[5], g = state[6], h = state[7];
    for (int i = 0; i < 64; ++i) {
        uint32_t T1 = h + EP1_32(e) + CH32(e, f, g) + K256[i] + W[i];
        uint32_t T2 = EP0_32(a) + MAJ32(a, b, c);
        h = g; g = f; f = e; e = d + T1;
        d = c; c = b; b = a; a = T1 + T2;
    }
    midstate[0] = state[0] + a;
    midstate[1] = state[1] + b;
    midstate[2] = state[2] + c;
    midstate[3] = state[3] + d;
    midstate[4] = state[4] + e;
    midstate[5] = state[5] + f;
    midstate[6] = state[6] + g;
    midstate[7] = state[7] + h;
}

bool pfta_system_init(PFTASystem *sys, const PFTAParams *params, WorkerKernelFunc kernel_fn) {
    if (!sys || !params || !kernel_fn) return false;
    memset(sys, 0, sizeof(*sys));
    sys->params = *params;
    sys->kernel_fn = kernel_fn;

    /* Extract core IDs from affinity mask */
    int core_ids[16];
    int count = 0;
    for (int bit = 0; bit < 64 && count < 16; ++bit) {
        if ((sys->params.affinity_mask >> bit) & 1) {
            core_ids[count++] = bit;
        }
    }
    if (count == 0) {
        /* Fallback: Gracemont E-cores 8..11 */
        core_ids[0] = 8; core_ids[1] = 9; core_ids[2] = 10; core_ids[3] = 11;
        count = 4;
    }
    if (sys->params.num_workers <= 0 || sys->params.num_workers > count) {
        sys->params.num_workers = count;
    }

    if (!telemetry_pdh_init(&sys->telemetry)) {
        return false;
    }

    if (sys->params.mode == PFTA_MODE_FIXED_CALIBRATED || sys->params.mode == PFTA_MODE_ADAPTIVE_CONTROL) {
        if (!worker_pool_init(&sys->pool, sys->params.num_workers, core_ids, kernel_fn)) {
            telemetry_pdh_cleanup(&sys->telemetry);
            return false;
        }
    }

    double p_bud = (sys->params.p_budget_watts > 0.0) ? sys->params.p_budget_watts : 22.0;
    double s_mar = (sys->params.safety_margin > 0.0 && sys->params.safety_margin <= 1.0) ? sys->params.safety_margin : 0.95;
    sys->target_power_limit = p_bud * s_mar;
    sys->hysteresis_watts = 1.0;
    sys->current_state = PFTA_STATE_STABLE_OPTIMAL;

    sys->initialized = true;
    return true;
}

bool pfta_system_run_trial(
    PFTASystem *sys,
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    PFTATrialResult *out_result
) {
    if (!sys || !sys->initialized || !header76 || count == 0 || !out_result) return false;
    memset(out_result, 0, sizeof(*out_result));

    uint32_t midstate[8];
    precompute_midstate_block(header76, midstate);

    uint32_t W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) | ((uint32_t)header76[66] << 8) | ((uint32_t)header76[67]);
    uint32_t W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) | ((uint32_t)header76[70] << 8) | ((uint32_t)header76[71]);
    uint32_t W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) | ((uint32_t)header76[74] << 8) | ((uint32_t)header76[75]);

    /* Extract core IDs */
    int assigned_cores[16];
    int num_cores = 0;
    for (int bit = 0; bit < 64 && num_cores < 16; ++bit) {
        if ((sys->params.affinity_mask >> bit) & 1) {
            assigned_cores[num_cores++] = bit;
        }
    }
    if (num_cores == 0) {
        assigned_cores[0] = 8; assigned_cores[1] = 9; assigned_cores[2] = 10; assigned_cores[3] = 11;
        num_cores = 4;
    }
    int active_workers = sys->params.num_workers;
    if (active_workers > num_cores) active_workers = num_cores;

    TelemetryResult te_res;
    int adjustments = 0;
    int violations = 0;
    PFTAControlState state = PFTA_STATE_STABLE_OPTIMAL;

    if (sys->params.mode == PFTA_MODE_FROZEN_HCC) {
        /* Mode 1: Pure Frozen HCC Baseline (Two-phase telemetry, zero in-loop polling) */
        telemetry_pdh_start(&sys->telemetry);

        HANDLE threads[16];
        DirectThreadParam params[16];
        uint32_t per_worker = (count / active_workers) & ~1U;

        for (int i = 0; i < active_workers; ++i) {
            params[i].kernel_fn = sys->kernel_fn;
            params[i].midstate = midstate;
            params[i].W0 = W0; params[i].W1 = W1; params[i].W2 = W2;
            params[i].start_nonce = start_nonce + i * per_worker;
            params[i].count = (i == active_workers - 1) ? (count - i * per_worker) : per_worker;
            params[i].core_id = assigned_cores[i % num_cores];
            params[i].thread_priority = sys->params.thread_priority;
            threads[i] = CreateThread(NULL, 0, direct_worker_thread, &params[i], 0, NULL);
        }

        WaitForMultipleObjects(active_workers, threads, TRUE, INFINITE);
        for (int i = 0; i < active_workers; ++i) CloseHandle(threads[i]);

        telemetry_pdh_stop(&sys->telemetry, &te_res);
    }
    else if (sys->params.mode == PFTA_MODE_MONITOR_ONLY) {
        /* Mode 2: Frozen HCC with Telemetry Monitoring Active, Control Actions Disabled */
        telemetry_pdh_start(&sys->telemetry);
        telemetry_pdh_start_monitoring(&sys->telemetry, sys->params.sampling_interval_ms, sys->params.ema_alpha);

        HANDLE threads[16];
        DirectThreadParam params[16];
        uint32_t per_worker = (count / active_workers) & ~1U;

        for (int i = 0; i < active_workers; ++i) {
            params[i].kernel_fn = sys->kernel_fn;
            params[i].midstate = midstate;
            params[i].W0 = W0; params[i].W1 = W1; params[i].W2 = W2;
            params[i].start_nonce = start_nonce + i * per_worker;
            params[i].count = (i == active_workers - 1) ? (count - i * per_worker) : per_worker;
            params[i].core_id = assigned_cores[i % num_cores];
            params[i].thread_priority = sys->params.thread_priority;
            threads[i] = CreateThread(NULL, 0, direct_worker_thread, &params[i], 0, NULL);
        }

        WaitForMultipleObjects(active_workers, threads, TRUE, INFINITE);
        for (int i = 0; i < active_workers; ++i) CloseHandle(threads[i]);

        telemetry_pdh_stop_monitoring(&sys->telemetry);
        telemetry_pdh_stop(&sys->telemetry, &te_res);
    }
    else if (sys->params.mode == PFTA_MODE_FIXED_CALIBRATED) {
        /* Mode 3: PFTA Fixed Calibrated Pool & Nonce Scheduler */
        telemetry_pdh_start(&sys->telemetry);

        worker_pool_dispatch(
            &sys->pool,
            midstate, W0, W1, W2,
            start_nonce,
            count,
            sys->params.chunk_size,
            active_workers,
            NULL
        );

        worker_pool_wait(&sys->pool);

        telemetry_pdh_stop(&sys->telemetry, &te_res);
    }
    else if (sys->params.mode == PFTA_MODE_ADAPTIVE_CONTROL) {
        /* Mode 4: PFTA Closed-Loop Adaptive Control with EMA and Hysteresis */
        telemetry_pdh_start(&sys->telemetry);
        telemetry_pdh_start_monitoring(&sys->telemetry, sys->params.sampling_interval_ms, sys->params.ema_alpha);

        worker_pool_set_throttle_us(&sys->pool, 0);
        worker_pool_dispatch(
            &sys->pool,
            midstate, W0, W1, W2,
            start_nonce,
            count,
            sys->params.chunk_size,
            active_workers,
            NULL
        );

        int consecutive_over = 0;
        int consecutive_under = 0;
        int current_throttle_us = 0;

        /* Adaptive controller supervision loop outside SHA compute path */
        while (InterlockedCompareExchange(&sys->pool.scheduler.hashes_completed, 0, 0) < (LONG)count) {
            Sleep(sys->params.sampling_interval_ms);

            double pkg_w = 0, pp0_w = 0, ema_w = 0;
            telemetry_pdh_get_latest(&sys->telemetry, &pkg_w, &pp0_w, &ema_w);

            if (pkg_w > sys->params.p_budget_watts) {
                violations++;
            }

            if (ema_w > sys->target_power_limit + sys->hysteresis_watts) {
                consecutive_over++;
                consecutive_under = 0;
                if (consecutive_over >= 3) {
                    /* Dwell passed: apply gentle pacing or reduce chunk size */
                    if (current_throttle_us < 20) {
                        current_throttle_us += 5;
                        worker_pool_set_throttle_us(&sys->pool, current_throttle_us);
                        adjustments++;
                        state = PFTA_STATE_THROTTLED_POWER;
                    }
                    consecutive_over = 0;
                }
            } else if (ema_w < sys->target_power_limit - sys->hysteresis_watts) {
                consecutive_under++;
                consecutive_over = 0;
                if (consecutive_under >= 3) {
                    /* Headroom available: restore full pacing */
                    if (current_throttle_us > 0) {
                        current_throttle_us -= 5;
                        if (current_throttle_us < 0) current_throttle_us = 0;
                        worker_pool_set_throttle_us(&sys->pool, current_throttle_us);
                        adjustments++;
                    }
                    state = PFTA_STATE_HEADROOM_EXPAND;
                    consecutive_under = 0;
                }
            } else {
                consecutive_over = 0;
                consecutive_under = 0;
                state = PFTA_STATE_STABLE_OPTIMAL;
            }
        }

        worker_pool_wait(&sys->pool);
        telemetry_pdh_stop_monitoring(&sys->telemetry);
        telemetry_pdh_stop(&sys->telemetry, &te_res);
    }

    double el = te_res.elapsed_seconds;
    if (el <= 0.0) el = 1e-9;
    double mhs = ((double)count / el) / 1e6;
    double j_per_hash_pkg = te_res.pkg_energy_joules / (double)count;
    double j_per_hash_pp0 = te_res.pp0_energy_joules / (double)count;
    double comp_pkg = FROZEN_BASELINE_JOULES / j_per_hash_pkg;
    double comp_pp0 = FROZEN_BASELINE_JOULES / j_per_hash_pp0;

    out_result->mode = sys->params.mode;
    out_result->hashes_completed = count;
    out_result->elapsed_seconds = el;
    out_result->throughput_mhs = mhs;
    out_result->pkg_energy_joules = te_res.pkg_energy_joules;
    out_result->pp0_energy_joules = te_res.pp0_energy_joules;
    out_result->pkg_power_watts = te_res.pkg_power_watts;
    out_result->pp0_power_watts = te_res.pp0_power_watts;
    out_result->non_pp0_power_watts = te_res.pkg_power_watts - te_res.pp0_power_watts;
    out_result->j_per_hash_pkg = j_per_hash_pkg;
    out_result->j_per_hash_pp0 = j_per_hash_pp0;
    out_result->compression_factor_pkg = comp_pkg;
    out_result->compression_factor_pp0 = comp_pp0;
    out_result->active_workers = active_workers;
    out_result->final_chunk_size = sys->params.chunk_size;
    out_result->final_state = state;
    out_result->control_adjustments_count = adjustments;
    out_result->power_violations_count = violations;

    /* Verify correctness sample */
    uint8_t sample_hdr[80];
    memcpy(sample_hdr, header76, 76);
    sample_hdr[76] = 0xAA; sample_hdr[77] = 0xBB; sample_hdr[78] = 0xCC; sample_hdr[79] = 0xDD;
    uint8_t act_dig[64], exp_dig[32];
    ref_oracle_sha256d(sample_hdr, 80, exp_dig);
    sys->kernel_fn(midstate, W0, W1, W2, 0xDDCCBBAA, 2, act_dig);
    out_result->certification_passed = (memcmp(act_dig, exp_dig, 32) == 0);

    return true;
}

void pfta_system_cleanup(PFTASystem *sys) {
    if (!sys || !sys->initialized) return;
    if (sys->params.mode == PFTA_MODE_FIXED_CALIBRATED || sys->params.mode == PFTA_MODE_ADAPTIVE_CONTROL) {
        worker_pool_destroy(&sys->pool);
    }
    telemetry_pdh_cleanup(&sys->telemetry);
    sys->initialized = false;
}

const char* pfta_mode_to_string(PFTAMode mode) {
    switch (mode) {
        case PFTA_MODE_FROZEN_HCC: return "Frozen HCC (No PFTA)";
        case PFTA_MODE_MONITOR_ONLY: return "Frozen HCC + PFTA Monitoring Only";
        case PFTA_MODE_FIXED_CALIBRATED: return "PFTA Fixed Calibrated Configuration";
        case PFTA_MODE_ADAPTIVE_CONTROL: return "PFTA Closed-Loop Adaptive Control";
        default: return "Unknown Mode";
    }
}

const char* pfta_control_state_to_string(PFTAControlState state) {
    switch (state) {
        case PFTA_STATE_STABLE_OPTIMAL: return "STABLE_OPTIMAL";
        case PFTA_STATE_HEADROOM_EXPAND: return "HEADROOM_EXPAND";
        case PFTA_STATE_THROTTLED_POWER: return "THROTTLED_POWER";
        case PFTA_STATE_POWER_VIOLATION: return "POWER_VIOLATION";
        default: return "UNKNOWN";
    }
}
