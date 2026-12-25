#ifndef PFTA_CONTROLLER_H
#define PFTA_CONTROLLER_H

#include "cpu_topology.h"
#include "telemetry.h"
#include "nonce_scheduler.h"
#include "power_controller.h"
#include "hcc_interface.h"
#include "reference_sha256d.h"
#include <windows.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    double p_budget_watts;
    double safety_margin;
    int initial_workers;
    int max_workers;
    uint32_t initial_batch_size;
    bool enable_dynamic_control;
    bool target_mode;
    uint8_t target_prefix[32];
} PFTAConfig;

typedef struct {
    uint64_t total_hashes_completed;
    double elapsed_seconds;
    double hashrate_mhs;
    double package_power_watts;
    double core_power_watts;
    double package_energy_joules;
    double core_energy_joules;
    double joules_per_hash;
    
    int active_workers;
    uint32_t final_batch_size;
    PFTAState final_state;
    BottleneckType identified_bottleneck;

    bool target_found;
    uint32_t winning_nonce;
    bool certification_passed;
} PFTARunResult;

typedef struct {
    PFTAConfig config;
    CPUTopology topology;
    TelemetryEngine telemetry;
    PowerController power_ctrl;
    NonceScheduler scheduler;

    HANDLE worker_threads[MAX_TOPOLOGY_CORES];
    int worker_core_ids[MAX_TOPOLOGY_CORES];
    volatile LONG worker_active_flags[MAX_TOPOLOGY_CORES];
    int current_worker_count;
    
    volatile LONG total_hashes_done;
    const uint8_t *active_header76;
    
    bool initialized;
} PFTAController;

/* Initialize PFTA Controller */
bool pfta_controller_init(PFTAController *ctrl, const PFTAConfig *config);

/* Destroy PFTA Controller and release threads */
void pfta_controller_destroy(PFTAController *ctrl);

/*
 * Execute a controlled PFTA search batch over a specified total nonce workload.
 * Dynamically regulates workers and batch size to maximize throughput under P_budget.
 */
bool pfta_controller_run_workload(
    PFTAController *ctrl,
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t total_nonces,
    PFTARunResult *out_result
);

/*
 * Execute a timed search under power control for 'duration_seconds'.
 */
bool pfta_controller_run_timed(
    PFTAController *ctrl,
    const uint8_t header76[76],
    uint32_t start_nonce,
    double duration_seconds,
    PFTARunResult *out_result
);

#ifdef __cplusplus
}
#endif

#endif /* PFTA_CONTROLLER_H */
