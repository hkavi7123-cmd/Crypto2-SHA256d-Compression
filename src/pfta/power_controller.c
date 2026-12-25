#include "power_controller.h"
#include <string.h>

void power_controller_init(
    PowerController *pc,
    double p_budget_watts,
    double safety_margin_ratio,
    int min_workers,
    int max_workers,
    uint32_t initial_batch_size
) {
    if (!pc) return;
    memset(pc, 0, sizeof(*pc));

    pc->p_budget_watts = (p_budget_watts > 0.0) ? p_budget_watts : 25.0;
    pc->safety_margin_ratio = (safety_margin_ratio > 0.0 && safety_margin_ratio <= 1.0) ? safety_margin_ratio : 0.95;
    pc->p_limit_watts = pc->p_budget_watts * pc->safety_margin_ratio;
    pc->headroom_threshold_watts = 2.0;

    pc->min_workers = (min_workers > 0) ? min_workers : 1;
    pc->max_workers = (max_workers >= pc->min_workers) ? max_workers : 4;
    pc->current_workers = pc->min_workers; /* Start conservatively as mandated */

    pc->min_batch_size = 1024;
    pc->max_batch_size = 1048576;
    pc->current_batch_size = (initial_batch_size >= 1024) ? initial_batch_size : 65536;

    pc->execution_mode = 0; /* Gracemont E-cores preferred first for maximum energy efficiency */
    pc->current_state = PFTA_STATE_INIT;
    pc->identified_bottleneck = BOTTLENECK_UNKNOWN;
}

void power_controller_update(
    PowerController *pc,
    double measured_pkg_watts,
    double measured_pp0_watts,
    double measured_throughput_mhs
) {
    if (!pc) return;

    pc->last_measured_pkg_watts = measured_pkg_watts;
    pc->last_measured_pp0_watts = measured_pp0_watts;
    pc->last_throughput_mhs = measured_throughput_mhs;

    double headroom = pc->p_limit_watts - measured_pkg_watts;
    pc->last_headroom_watts = headroom;

    if (measured_pkg_watts >= pc->p_limit_watts) {
        /* Power limit exceeded: Throttle workers or reduce batch */
        pc->consecutive_power_limit_hits++;
        pc->consecutive_underutilized_hits = 0;
        pc->current_state = PFTA_STATE_POWER_LIMITED;
        pc->identified_bottleneck = BOTTLENECK_POWER_LIMITED;

        if (pc->current_workers > pc->min_workers) {
            pc->current_workers--;
        } else if (pc->current_batch_size > pc->min_batch_size) {
            pc->current_batch_size /= 2;
        }
    } else if (headroom > pc->headroom_threshold_watts) {
        /* Headroom available: Can scale workers or batch */
        pc->consecutive_underutilized_hits++;
        pc->consecutive_power_limit_hits = 0;

        if (pc->current_workers < pc->max_workers) {
            pc->current_state = PFTA_STATE_UNDERUTILIZED;
            pc->current_workers++;
            if (pc->current_batch_size < pc->max_batch_size) {
                pc->current_batch_size *= 2;
                if (pc->current_batch_size > pc->max_batch_size) {
                    pc->current_batch_size = pc->max_batch_size;
                }
            }
        } else {
            /* Maximum parallelism already reached while power is still under budget! */
            pc->current_state = PFTA_STATE_COMPUTE_LIMITED;
            pc->identified_bottleneck = BOTTLENECK_CPU_COMPUTE_LIMITED;
        }
    } else {
        /* Operating normally within safety margin */
        pc->current_state = PFTA_STATE_NORMAL;
        pc->consecutive_power_limit_hits = 0;
        pc->consecutive_underutilized_hits = 0;

        if (pc->current_workers >= pc->max_workers) {
            pc->identified_bottleneck = BOTTLENECK_CPU_COMPUTE_LIMITED;
        } else {
            pc->identified_bottleneck = BOTTLENECK_POWER_LIMITED;
        }
    }
}

const char* pfta_state_to_string(PFTAState state) {
    switch (state) {
        case PFTA_STATE_INIT: return "INIT";
        case PFTA_STATE_UNDERUTILIZED: return "UNDERUTILIZED";
        case PFTA_STATE_NORMAL: return "NORMAL";
        case PFTA_STATE_POWER_LIMITED: return "POWER_LIMITED";
        case PFTA_STATE_THERMAL_LIMITED: return "THERMAL_LIMITED";
        case PFTA_STATE_COMPUTE_LIMITED: return "COMPUTE_LIMITED";
        default: return "UNKNOWN";
    }
}

const char* bottleneck_to_string(BottleneckType bottleneck) {
    switch (bottleneck) {
        case BOTTLENECK_POWER_LIMITED: return "POWER_LIMITED";
        case BOTTLENECK_CPU_COMPUTE_LIMITED: return "CPU_COMPUTE_LIMITED";
        case BOTTLENECK_SHA_LATENCY_LIMITED: return "SHA_LATENCY_LIMITED";
        case BOTTLENECK_MEMORY_LIMITED: return "MEMORY_LIMITED";
        case BOTTLENECK_THERMAL_LIMITED: return "THERMAL_LIMITED";
        case BOTTLENECK_SCHEDULER_LIMITED: return "SCHEDULER_LIMITED";
        case BOTTLENECK_TELEMETRY_LIMITED: return "TELEMETRY_LIMITED";
        default: return "UNKNOWN";
    }
}
