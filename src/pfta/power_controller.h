#ifndef POWER_CONTROLLER_H
#define POWER_CONTROLLER_H

#include <stdint.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    PFTA_STATE_INIT = 0,
    PFTA_STATE_UNDERUTILIZED,
    PFTA_STATE_NORMAL,
    PFTA_STATE_POWER_LIMITED,
    PFTA_STATE_THERMAL_LIMITED,
    PFTA_STATE_COMPUTE_LIMITED
} PFTAState;

typedef enum {
    BOTTLENECK_UNKNOWN = 0,
    BOTTLENECK_POWER_LIMITED,
    BOTTLENECK_CPU_COMPUTE_LIMITED,
    BOTTLENECK_SHA_LATENCY_LIMITED,
    BOTTLENECK_MEMORY_LIMITED,
    BOTTLENECK_THERMAL_LIMITED,
    BOTTLENECK_SCHEDULER_LIMITED,
    BOTTLENECK_TELEMETRY_LIMITED
} BottleneckType;

typedef struct {
    double p_budget_watts;
    double safety_margin_ratio; /* e.g. 0.95 */
    double p_limit_watts;       /* p_budget * safety_margin_ratio */
    double headroom_threshold_watts; /* e.g. 2.0 W */
    
    int min_workers;
    int max_workers;
    int current_workers;
    
    uint32_t min_batch_size;
    uint32_t max_batch_size;
    uint32_t current_batch_size;

    int execution_mode; /* 0: E-cores first, 1: P-cores first, 2: Symmetric */

    PFTAState current_state;
    BottleneckType identified_bottleneck;

    /* Telemetry tracking */
    double last_measured_pkg_watts;
    double last_measured_pp0_watts;
    double last_headroom_watts;
    double last_throughput_mhs;

    int consecutive_power_limit_hits;
    int consecutive_underutilized_hits;
} PowerController;

/* Initialize power controller */
void power_controller_init(
    PowerController *pc,
    double p_budget_watts,
    double safety_margin_ratio,
    int min_workers,
    int max_workers,
    uint32_t initial_batch_size
);

/* Update power measurements and calculate headroom */
void power_controller_update(
    PowerController *pc,
    double measured_pkg_watts,
    double measured_pp0_watts,
    double measured_throughput_mhs
);

/* Returns string description of current state */
const char* pfta_state_to_string(PFTAState state);

/* Returns string description of identified bottleneck */
const char* bottleneck_to_string(BottleneckType bottleneck);

#ifdef __cplusplus
}
#endif

#endif /* POWER_CONTROLLER_H */
