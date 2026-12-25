#ifndef PFTA_BENCHMARK_H
#define PFTA_BENCHMARK_H

#include "pfta_controller.h"
#include <stdint.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    double median;
    double mean;
    double min;
    double max;
    double stddev;
    double cv_percent;
} MetricStats;

typedef struct {
    int trial_index;
    const char *mode; /* "BASELINE", "HCC", "PFTA" */
    uint64_t hashes;
    double elapsed_seconds;
    double hashrate_mhs;
    double package_power_watts;
    double core_power_watts;
    double package_energy_joules;
    double core_energy_joules;
    double joules_per_hash;
    int workers;
    uint32_t batch_size;
    const char *state;
    const char *bottleneck;
    bool certification_passed;
} TrialRecord;

typedef struct {
    int num_trials;
    MetricStats hashrate_stats;
    MetricStats power_stats;
    MetricStats pp0_power_stats;
    MetricStats energy_per_hash_stats;
    MetricStats elapsed_stats;
} BenchmarkSuiteStats;

typedef struct {
    BenchmarkSuiteStats baseline_stats;
    BenchmarkSuiteStats hcc_stats;
    BenchmarkSuiteStats pfta_stats;

    double k_e_energy_factor;
    double k_h_throughput_factor;
    double power_normalized_factor;
    double conversion_efficiency_percent;

    double baseline_power_w;
    double pfta_power_w;
    double baseline_j_per_hash;
    double pfta_j_per_hash;

    uint64_t exact_vectors_verified;
    uint64_t false_positives;
    uint64_t false_negatives;
    uint64_t mismatches;

    BottleneckType measured_bottleneck;
    const char *final_status_verdict;
} PFTAFinalSummary;

/* Compute stats across an array of doubles */
void benchmark_compute_stats(const double *values, int count, MetricStats *stats);

/* Execute single baseline trial */
bool benchmark_run_single_baseline(
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    int num_threads,
    TrialRecord *out_record
);

/* Execute single static HCC trial */
bool benchmark_run_single_hcc(
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    int num_threads,
    TrialRecord *out_record
);

/* Execute single PFTA trial under closed-loop control */
bool benchmark_run_single_pfta(
    PFTAController *ctrl,
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    TrialRecord *out_record
);

/*
 * Full 30-Trial Interleaved Benchmark Protocol:
 * Alternates: Baseline, PFTA, Baseline, PFTA...
 * Produces comprehensive statistical distribution and JSON/CSV reports.
 */
bool benchmark_run_interleaved_suite(
    int num_trials_per_mode,
    uint32_t workload_per_trial,
    double p_budget_target_watts,
    PFTAFinalSummary *out_summary
);

/* Run Worker Count Sweep: 1, 2, 4, 6, 8, 12 workers */
bool benchmark_run_worker_sweep(
    const uint8_t header76[76],
    uint32_t workload_per_test
);

/* Run Batch Size Sweep: 1K, 4K, 16K, 64K, 256K, 1M */
bool benchmark_run_batch_sweep(
    const uint8_t header76[76],
    uint32_t total_workload
);

#ifdef __cplusplus
}
#endif

#endif /* PFTA_BENCHMARK_H */
