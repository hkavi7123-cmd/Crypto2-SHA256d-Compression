#ifndef PFTA_CONTROLLER_H
#define PFTA_CONTROLLER_H

#include <stdint.h>
#include <stdbool.h>
#include "telemetry_pdh.h"
#include "pfta_scheduler.h"

typedef enum {
    PFTA_MODE_FROZEN_HCC = 0,         /* Mode 1: Static partition, zero monitoring, frozen HCC */
    PFTA_MODE_MONITOR_ONLY = 1,       /* Mode 2: Static partition, telemetry monitoring active, no control */
    PFTA_MODE_FIXED_CALIBRATED = 2,   /* Mode 3: Persistent pool, disjoint scheduler, fixed calibrated settings */
    PFTA_MODE_ADAPTIVE_CONTROL = 3    /* Mode 4: Dynamic closed-loop power regulation with EMA & hysteresis */
} PFTAMode;

typedef enum {
    PFTA_STATE_STABLE_OPTIMAL = 0,
    PFTA_STATE_HEADROOM_EXPAND,
    PFTA_STATE_THROTTLED_POWER,
    PFTA_STATE_POWER_VIOLATION
} PFTAControlState;

typedef struct {
    PFTAMode mode;
    double p_budget_watts;
    double safety_margin;           /* e.g. 0.95 */
    int num_workers;
    uint32_t chunk_size;
    int sampling_interval_ms;       /* e.g. 50ms */
    double ema_alpha;               /* e.g. 0.3 */
    DWORD_PTR affinity_mask;        /* e.g. 0x0F00 */
    int thread_priority;
} PFTAParams;

typedef struct {
    PFTAMode mode;
    uint64_t hashes_completed;
    double elapsed_seconds;
    double throughput_mhs;
    double pkg_energy_joules;
    double pp0_energy_joules;
    double pkg_power_watts;
    double pp0_power_watts;
    double non_pp0_power_watts;
    double j_per_hash_pkg;
    double j_per_hash_pp0;
    double compression_factor_pkg;
    double compression_factor_pp0;
    int active_workers;
    uint32_t final_chunk_size;
    PFTAControlState final_state;
    int control_adjustments_count;
    int power_violations_count;
    bool certification_passed;
} PFTATrialResult;

typedef struct {
    PFTAParams params;
    WorkerPool pool;
    TelemetryEngine telemetry;
    WorkerKernelFunc kernel_fn;
    bool initialized;

    /* Adaptive controller internal state */
    double target_power_limit;
    double hysteresis_watts;
    int consecutive_over_budget;
    int consecutive_under_budget;
    PFTAControlState current_state;
    int total_adjustments;
    int total_violations;
} PFTASystem;

/* Initialize the PFTA controller system */
bool pfta_system_init(PFTASystem *sys, const PFTAParams *params, WorkerKernelFunc kernel_fn);

/* Execute a single trial under the configured PFTA mode */
bool pfta_system_run_trial(
    PFTASystem *sys,
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    PFTATrialResult *out_result
);

/* Clean up PFTA controller system */
void pfta_system_cleanup(PFTASystem *sys);

const char* pfta_mode_to_string(PFTAMode mode);
const char* pfta_control_state_to_string(PFTAControlState state);

#endif /* PFTA_CONTROLLER_H */
