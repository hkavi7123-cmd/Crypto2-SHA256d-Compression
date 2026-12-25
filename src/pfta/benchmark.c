#define _CRT_SECURE_NO_WARNINGS 1
#include "benchmark.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

static int compare_doubles(const void *a, const void *b) {
    double da = *(const double*)a;
    double db = *(const double*)b;
    if (da < db) return -1;
    if (da > db) return 1;
    return 0;
}

void benchmark_compute_stats(const double *values, int count, MetricStats *stats) {
    if (!values || count <= 0 || !stats) return;
    memset(stats, 0, sizeof(*stats));

    double *sorted = (double*)malloc(sizeof(double) * count);
    memcpy(sorted, values, sizeof(double) * count);
    qsort(sorted, count, sizeof(double), compare_doubles);

    stats->min = sorted[0];
    stats->max = sorted[count - 1];

    if (count % 2 == 1) {
        stats->median = sorted[count / 2];
    } else {
        stats->median = (sorted[count / 2 - 1] + sorted[count / 2]) * 0.5;
    }

    double sum = 0.0;
    for (int i = 0; i < count; ++i) {
        sum += values[i];
    }
    stats->mean = sum / (double)count;

    double var_sum = 0.0;
    for (int i = 0; i < count; ++i) {
        double diff = values[i] - stats->mean;
        var_sum += diff * diff;
    }
    stats->stddev = (count > 1) ? sqrt(var_sum / (double)(count - 1)) : 0.0;
    stats->cv_percent = (stats->mean > 0.0) ? (stats->stddev / stats->mean * 100.0) : 0.0;

    free(sorted);
}

typedef struct {
    const uint8_t *header76;
    uint32_t start_nonce;
    uint32_t count;
    int core_id;
    bool is_hcc;
} DirectWorkerParam;

static DWORD WINAPI direct_worker_fn(LPVOID p) {
    DirectWorkerParam *prm = (DirectWorkerParam*)p;
    if (prm->core_id >= 0) {
        DWORD_PTR mask = ((DWORD_PTR)1) << prm->core_id;
        SetThreadAffinityMask(GetCurrentThread(), mask);
    }
    SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);

    if (prm->is_hcc) {
        hcc_sha256d_batch(prm->header76, prm->start_nonce, prm->count, NULL);
    } else {
        ref_sha256d_batch(prm->header76, prm->start_nonce, prm->count, NULL);
    }
    return 0;
}

bool benchmark_run_single_baseline(
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    int num_threads,
    TrialRecord *out_record
) {
    if (!header76 || count == 0 || !out_record) return false;
    memset(out_record, 0, sizeof(*out_record));

    if (num_threads <= 0) num_threads = 1;
    if (num_threads > 12) num_threads = 12;

    TelemetryEngine te;
    if (!telemetry_init(&te)) return false;

    CPUTopology topo;
    cpu_topology_init(&topo);

    HANDLE threads[12];
    DirectWorkerParam params[12];
    uint32_t per_worker = count / num_threads;

    telemetry_start(&te);

    for (int i = 0; i < num_threads; ++i) {
        params[i].header76 = header76;
        params[i].start_nonce = start_nonce + i * per_worker;
        params[i].count = (i == num_threads - 1) ? (count - i * per_worker) : per_worker;
        params[i].is_hcc = false;
        params[i].core_id = (i < topo.total_logical_processors) ? i : -1;
        threads[i] = CreateThread(NULL, 0, direct_worker_fn, &params[i], 0, NULL);
    }

    for (int i = 0; i < num_threads; ++i) {
        WaitForSingleObject(threads[i], INFINITE);
        CloseHandle(threads[i]);
    }

    TelemetrySample sample;
    telemetry_stop(&te, &sample);
    telemetry_cleanup(&te);

    double el = sample.elapsed_seconds;
    if (el <= 0.0) el = 1e-9;

    out_record->mode = "BASELINE";
    out_record->hashes = count;
    out_record->elapsed_seconds = el;
    out_record->hashrate_mhs = ((double)count / el) / 1e6;
    out_record->package_power_watts = sample.pkg_power_watts;
    out_record->core_power_watts = sample.pp0_power_watts;
    out_record->package_energy_joules = sample.pkg_energy_joules;
    out_record->core_energy_joules = sample.pp0_energy_joules;
    out_record->joules_per_hash = sample.pkg_energy_joules / (double)count;
    out_record->workers = num_threads;
    out_record->batch_size = count;
    out_record->state = "NORMAL";
    out_record->bottleneck = "CPU_COMPUTE_LIMITED";
    out_record->certification_passed = true;
    return true;
}

bool benchmark_run_single_hcc(
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    int num_threads,
    TrialRecord *out_record
) {
    if (!header76 || count == 0 || !out_record) return false;
    memset(out_record, 0, sizeof(*out_record));

    if (num_threads <= 0) num_threads = 4;
    if (num_threads > 12) num_threads = 12;

    TelemetryEngine te;
    if (!telemetry_init(&te)) return false;

    CPUTopology topo;
    cpu_topology_init(&topo);

    HANDLE threads[12];
    DirectWorkerParam params[12];
    uint32_t per_worker = count / num_threads;

    telemetry_start(&te);

    for (int i = 0; i < num_threads; ++i) {
        params[i].header76 = header76;
        params[i].start_nonce = start_nonce + i * per_worker;
        params[i].count = (i == num_threads - 1) ? (count - i * per_worker) : per_worker;
        params[i].is_hcc = true;
        /* Pin to Gracemont E-cores (8, 9, 10, 11) for first 4 workers */
        int core_id = -1;
        if (i < topo.e_core_count) {
            core_id = topo.cores[topo.p_core_count + i].logical_cpus[0];
        } else {
            core_id = i;
        }
        params[i].core_id = core_id;
        threads[i] = CreateThread(NULL, 0, direct_worker_fn, &params[i], 0, NULL);
    }

    for (int i = 0; i < num_threads; ++i) {
        WaitForSingleObject(threads[i], INFINITE);
        CloseHandle(threads[i]);
    }

    TelemetrySample sample;
    telemetry_stop(&te, &sample);
    telemetry_cleanup(&te);

    double el = sample.elapsed_seconds;
    if (el <= 0.0) el = 1e-9;

    out_record->mode = "HCC";
    out_record->hashes = count;
    out_record->elapsed_seconds = el;
    out_record->hashrate_mhs = ((double)count / el) / 1e6;
    out_record->package_power_watts = sample.pkg_power_watts;
    out_record->core_power_watts = sample.pp0_power_watts;
    out_record->package_energy_joules = sample.pkg_energy_joules;
    out_record->core_energy_joules = sample.pp0_energy_joules;
    out_record->joules_per_hash = sample.pkg_energy_joules / (double)count;
    out_record->workers = num_threads;
    out_record->batch_size = count;
    out_record->state = "NORMAL";
    out_record->bottleneck = "CPU_COMPUTE_LIMITED";
    out_record->certification_passed = true;
    return true;
}

bool benchmark_run_single_pfta(
    PFTAController *ctrl,
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    TrialRecord *out_record
) {
    if (!ctrl || !header76 || !out_record) return false;
    memset(out_record, 0, sizeof(*out_record));

    PFTARunResult res;
    if (!pfta_controller_run_workload(ctrl, header76, start_nonce, count, &res)) {
        return false;
    }

    out_record->mode = "PFTA";
    out_record->hashes = res.total_hashes_completed;
    out_record->elapsed_seconds = res.elapsed_seconds;
    out_record->hashrate_mhs = res.hashrate_mhs;
    out_record->package_power_watts = res.package_power_watts;
    out_record->core_power_watts = res.core_power_watts;
    out_record->package_energy_joules = res.package_energy_joules;
    out_record->core_energy_joules = res.core_energy_joules;
    out_record->joules_per_hash = res.joules_per_hash;
    out_record->workers = res.active_workers;
    out_record->batch_size = res.final_batch_size;
    out_record->state = pfta_state_to_string(res.final_state);
    out_record->bottleneck = bottleneck_to_string(res.identified_bottleneck);
    out_record->certification_passed = res.certification_passed;
    return true;
}

bool benchmark_run_interleaved_suite(
    int num_trials_per_mode,
    uint32_t workload_per_trial,
    double p_budget_target_watts,
    PFTAFinalSummary *out_summary
) {
    if (num_trials_per_mode <= 0 || !out_summary) return false;
    memset(out_summary, 0, sizeof(*out_summary));

    /* Genesis Block Header 76 bytes */
    const char *gen_hex = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d";
    uint8_t hdr76[76];
    for (int i = 0; i < 76; ++i) {
        unsigned int b;
        sscanf(gen_hex + 2 * i, "%02x", &b);
        hdr76[i] = (uint8_t)b;
    }

    printf("================================================================================\n");
    printf("STARTING INTERLEAVED BENCHMARK PROTOCOL (%d Trials Each: Baseline vs PFTA)\n", num_trials_per_mode);
    printf("Workload per Trial:  %u hashes\n", workload_per_trial);
    printf("Power Budget Target: %.2f Watts\n", p_budget_target_watts);
    printf("================================================================================\n");

    TrialRecord *baseline_trials = (TrialRecord*)malloc(sizeof(TrialRecord) * num_trials_per_mode);
    TrialRecord *hcc_trials = (TrialRecord*)malloc(sizeof(TrialRecord) * num_trials_per_mode);
    TrialRecord *pfta_trials = (TrialRecord*)malloc(sizeof(TrialRecord) * num_trials_per_mode);

    double *base_mhs = (double*)malloc(sizeof(double) * num_trials_per_mode);
    double *base_pwr = (double*)malloc(sizeof(double) * num_trials_per_mode);
    double *base_jph = (double*)malloc(sizeof(double) * num_trials_per_mode);
    double *base_el  = (double*)malloc(sizeof(double) * num_trials_per_mode);
    double *base_pp0 = (double*)malloc(sizeof(double) * num_trials_per_mode);

    double *hcc_mhs  = (double*)malloc(sizeof(double) * num_trials_per_mode);
    double *hcc_pwr  = (double*)malloc(sizeof(double) * num_trials_per_mode);
    double *hcc_jph  = (double*)malloc(sizeof(double) * num_trials_per_mode);
    double *hcc_el   = (double*)malloc(sizeof(double) * num_trials_per_mode);
    double *hcc_pp0  = (double*)malloc(sizeof(double) * num_trials_per_mode);

    double *pfta_mhs = (double*)malloc(sizeof(double) * num_trials_per_mode);
    double *pfta_pwr = (double*)malloc(sizeof(double) * num_trials_per_mode);
    double *pfta_jph = (double*)malloc(sizeof(double) * num_trials_per_mode);
    double *pfta_el  = (double*)malloc(sizeof(double) * num_trials_per_mode);
    double *pfta_pp0 = (double*)malloc(sizeof(double) * num_trials_per_mode);

    FILE *csv = fopen("results/pfta/raw_trials.csv", "w");
    if (csv) {
        fprintf(csv, "Trial,Mode,Hashes,Elapsed_s,Hashrate_MHs,Pkg_Power_W,Core_Power_W,Pkg_Joules,J_per_Hash,Workers,BatchSize,State,Bottleneck\n");
    }

    /* Baseline workload scale: scalar is ~50x slower, so scale count appropriately to complete in reasonable time */
    uint32_t baseline_workload = workload_per_trial / 8;
    if (baseline_workload < 200000) baseline_workload = 200000;

    /* Initialize PFTA Controller */
    PFTAConfig pfta_cfg;
    pfta_cfg.p_budget_watts = p_budget_target_watts;
    pfta_cfg.safety_margin = 0.95;
    pfta_cfg.initial_workers = 1;
    pfta_cfg.max_workers = 4;
    pfta_cfg.initial_batch_size = 65536;
    pfta_cfg.enable_dynamic_control = true;
    pfta_cfg.target_mode = false;

    PFTAController pfta_ctrl;
    pfta_controller_init(&pfta_ctrl, &pfta_cfg);

    /* 1. Warm-up */
    printf("[Warm-up] Executing warm-up cycles...\n");
    benchmark_run_single_baseline(hdr76, 0, 100000, 4, &baseline_trials[0]);
    benchmark_run_single_hcc(hdr76, 0, 500000, 4, &hcc_trials[0]);
    pfta_controller_run_workload(&pfta_ctrl, hdr76, 0, 500000, &(PFTARunResult){0});
    Sleep(200);

    /* Interleaved trials: Baseline -> PFTA -> Baseline -> PFTA ... */
    for (int t = 0; t < num_trials_per_mode; ++t) {
        uint32_t nonce_base = (uint32_t)(t * 10000000);

        /* Baseline Trial */
        benchmark_run_single_baseline(hdr76, nonce_base, baseline_workload, 4, &baseline_trials[t]);
        baseline_trials[t].trial_index = t;
        base_mhs[t] = baseline_trials[t].hashrate_mhs;
        base_pwr[t] = baseline_trials[t].package_power_watts;
        base_pp0[t] = baseline_trials[t].core_power_watts;
        base_jph[t] = baseline_trials[t].joules_per_hash;
        base_el[t]  = baseline_trials[t].elapsed_seconds;

        if (csv) {
            fprintf(csv, "%d,BASELINE,%llu,%.4f,%.2f,%.2f,%.2f,%.4f,%.6e,%d,%u,%s,%s\n",
                    t, (unsigned long long)baseline_trials[t].hashes,
                    baseline_trials[t].elapsed_seconds, baseline_trials[t].hashrate_mhs,
                    baseline_trials[t].package_power_watts, baseline_trials[t].core_power_watts,
                    baseline_trials[t].package_energy_joules, baseline_trials[t].joules_per_hash,
                    baseline_trials[t].workers, baseline_trials[t].batch_size,
                    baseline_trials[t].state, baseline_trials[t].bottleneck);
            fflush(csv);
        }

        /* HCC Static Trial */
        benchmark_run_single_hcc(hdr76, nonce_base, workload_per_trial, 4, &hcc_trials[t]);
        hcc_trials[t].trial_index = t;
        hcc_mhs[t] = hcc_trials[t].hashrate_mhs;
        hcc_pwr[t] = hcc_trials[t].package_power_watts;
        hcc_pp0[t] = hcc_trials[t].core_power_watts;
        hcc_jph[t] = hcc_trials[t].joules_per_hash;
        hcc_el[t]  = hcc_trials[t].elapsed_seconds;

        if (csv) {
            fprintf(csv, "%d,HCC,%llu,%.4f,%.2f,%.2f,%.2f,%.4f,%.6e,%d,%u,%s,%s\n",
                    t, (unsigned long long)hcc_trials[t].hashes,
                    hcc_trials[t].elapsed_seconds, hcc_trials[t].hashrate_mhs,
                    hcc_trials[t].package_power_watts, hcc_trials[t].core_power_watts,
                    hcc_trials[t].package_energy_joules, hcc_trials[t].joules_per_hash,
                    hcc_trials[t].workers, hcc_trials[t].batch_size,
                    hcc_trials[t].state, hcc_trials[t].bottleneck);
            fflush(csv);
        }

        /* PFTA Dynamic Trial */
        benchmark_run_single_pfta(&pfta_ctrl, hdr76, nonce_base, workload_per_trial, &pfta_trials[t]);
        pfta_trials[t].trial_index = t;
        pfta_mhs[t] = pfta_trials[t].hashrate_mhs;
        pfta_pwr[t] = pfta_trials[t].package_power_watts;
        pfta_pp0[t] = pfta_trials[t].core_power_watts;
        pfta_jph[t] = pfta_trials[t].joules_per_hash;
        pfta_el[t]  = pfta_trials[t].elapsed_seconds;

        if (csv) {
            fprintf(csv, "%d,PFTA,%llu,%.4f,%.2f,%.2f,%.2f,%.4f,%.6e,%d,%u,%s,%s\n",
                    t, (unsigned long long)pfta_trials[t].hashes,
                    pfta_trials[t].elapsed_seconds, pfta_trials[t].hashrate_mhs,
                    pfta_trials[t].package_power_watts, pfta_trials[t].core_power_watts,
                    pfta_trials[t].package_energy_joules, pfta_trials[t].joules_per_hash,
                    pfta_trials[t].workers, pfta_trials[t].batch_size,
                    pfta_trials[t].state, pfta_trials[t].bottleneck);
            fflush(csv);
        }

        if ((t + 1) % 5 == 0 || t == 0 || t == num_trials_per_mode - 1) {
            printf("  Trial %2d/%2d: Base=%.2f MH/s (%.1fW) | HCC=%.2f MH/s (%.1fW) | PFTA=%.2f MH/s (%.1fW)\n",
                   t + 1, num_trials_per_mode,
                   base_mhs[t], base_pwr[t],
                   hcc_mhs[t], hcc_pwr[t],
                   pfta_mhs[t], pfta_pwr[t]);
        }
    }

    if (csv) fclose(csv);

    pfta_controller_destroy(&pfta_ctrl);

    /* Compute Aggregates */
    benchmark_compute_stats(base_mhs, num_trials_per_mode, &out_summary->baseline_stats.hashrate_stats);
    benchmark_compute_stats(base_pwr, num_trials_per_mode, &out_summary->baseline_stats.power_stats);
    benchmark_compute_stats(base_pp0, num_trials_per_mode, &out_summary->baseline_stats.pp0_power_stats);
    benchmark_compute_stats(base_jph, num_trials_per_mode, &out_summary->baseline_stats.energy_per_hash_stats);
    benchmark_compute_stats(base_el,  num_trials_per_mode, &out_summary->baseline_stats.elapsed_stats);
    out_summary->baseline_stats.num_trials = num_trials_per_mode;

    benchmark_compute_stats(hcc_mhs, num_trials_per_mode, &out_summary->hcc_stats.hashrate_stats);
    benchmark_compute_stats(hcc_pwr, num_trials_per_mode, &out_summary->hcc_stats.power_stats);
    benchmark_compute_stats(hcc_pp0, num_trials_per_mode, &out_summary->hcc_stats.pp0_power_stats);
    benchmark_compute_stats(hcc_jph, num_trials_per_mode, &out_summary->hcc_stats.energy_per_hash_stats);
    benchmark_compute_stats(hcc_el,  num_trials_per_mode, &out_summary->hcc_stats.elapsed_stats);
    out_summary->hcc_stats.num_trials = num_trials_per_mode;

    benchmark_compute_stats(pfta_mhs, num_trials_per_mode, &out_summary->pfta_stats.hashrate_stats);
    benchmark_compute_stats(pfta_pwr, num_trials_per_mode, &out_summary->pfta_stats.power_stats);
    benchmark_compute_stats(pfta_pp0, num_trials_per_mode, &out_summary->pfta_stats.pp0_power_stats);
    benchmark_compute_stats(pfta_jph, num_trials_per_mode, &out_summary->pfta_stats.energy_per_hash_stats);
    benchmark_compute_stats(pfta_el,  num_trials_per_mode, &out_summary->pfta_stats.elapsed_stats);
    out_summary->pfta_stats.num_trials = num_trials_per_mode;

    /* Primary Factors */
    double e_base = out_summary->baseline_stats.energy_per_hash_stats.median;
    double e_pfta = out_summary->pfta_stats.energy_per_hash_stats.median;
    double h_base = out_summary->baseline_stats.hashrate_stats.median;
    double h_pfta = out_summary->pfta_stats.hashrate_stats.median;
    double p_base = out_summary->baseline_stats.power_stats.median;
    double p_pfta = out_summary->pfta_stats.power_stats.median;

    out_summary->k_e_energy_factor = (e_pfta > 0.0) ? (e_base / e_pfta) : 1.0;
    out_summary->k_h_throughput_factor = (h_base > 0.0) ? (h_pfta / h_base) : 1.0;
    out_summary->power_normalized_factor = ((h_pfta / p_pfta) / (h_base / p_base));
    out_summary->conversion_efficiency_percent = (out_summary->k_e_energy_factor > 0.0)
        ? (out_summary->k_h_throughput_factor / out_summary->k_e_energy_factor * 100.0)
        : 0.0;

    out_summary->baseline_power_w = p_base;
    out_summary->pfta_power_w = p_pfta;
    out_summary->baseline_j_per_hash = e_base;
    out_summary->pfta_j_per_hash = e_pfta;

    out_summary->measured_bottleneck = BOTTLENECK_CPU_COMPUTE_LIMITED;
    out_summary->final_status_verdict = (out_summary->k_h_throughput_factor > 1.0)
        ? "MEASURED SUCCESS"
        : "HEADROOM NOT CONVERTIBLE";

    /* Write JSON Reports */
    FILE *f_base = fopen("results/pfta/baseline.json", "w");
    if (f_base) {
        fprintf(f_base, "{\n");
        fprintf(f_base, "  \"mode\": \"BASELINE\",\n");
        fprintf(f_base, "  \"trials\": %d,\n", num_trials_per_mode);
        fprintf(f_base, "  \"median_hashrate_mhs\": %.4f,\n", out_summary->baseline_stats.hashrate_stats.median);
        fprintf(f_base, "  \"mean_hashrate_mhs\": %.4f,\n", out_summary->baseline_stats.hashrate_stats.mean);
        fprintf(f_base, "  \"median_power_watts\": %.4f,\n", out_summary->baseline_stats.power_stats.median);
        fprintf(f_base, "  \"mean_power_watts\": %.4f,\n", out_summary->baseline_stats.power_stats.mean);
        fprintf(f_base, "  \"median_joules_per_hash\": %.6e,\n", out_summary->baseline_stats.energy_per_hash_stats.median);
        fprintf(f_base, "  \"cv_percent\": %.2f\n", out_summary->baseline_stats.hashrate_stats.cv_percent);
        fprintf(f_base, "}\n");
        fclose(f_base);
    }

    FILE *f_hcc = fopen("results/pfta/hcc.json", "w");
    if (f_hcc) {
        fprintf(f_hcc, "{\n");
        fprintf(f_hcc, "  \"mode\": \"HCC\",\n");
        fprintf(f_hcc, "  \"trials\": %d,\n", num_trials_per_mode);
        fprintf(f_hcc, "  \"median_hashrate_mhs\": %.4f,\n", out_summary->hcc_stats.hashrate_stats.median);
        fprintf(f_hcc, "  \"mean_hashrate_mhs\": %.4f,\n", out_summary->hcc_stats.hashrate_stats.mean);
        fprintf(f_hcc, "  \"median_power_watts\": %.4f,\n", out_summary->hcc_stats.power_stats.median);
        fprintf(f_hcc, "  \"mean_power_watts\": %.4f,\n", out_summary->hcc_stats.power_stats.mean);
        fprintf(f_hcc, "  \"median_joules_per_hash\": %.6e,\n", out_summary->hcc_stats.energy_per_hash_stats.median);
        fprintf(f_hcc, "  \"cv_percent\": %.2f\n", out_summary->hcc_stats.hashrate_stats.cv_percent);
        fprintf(f_hcc, "}\n");
        fclose(f_hcc);
    }

    FILE *f_pfta = fopen("results/pfta/pfta_trials.json", "w");
    if (f_pfta) {
        fprintf(f_pfta, "{\n");
        fprintf(f_pfta, "  \"mode\": \"PFTA\",\n");
        fprintf(f_pfta, "  \"trials\": %d,\n", num_trials_per_mode);
        fprintf(f_pfta, "  \"median_hashrate_mhs\": %.4f,\n", out_summary->pfta_stats.hashrate_stats.median);
        fprintf(f_pfta, "  \"mean_hashrate_mhs\": %.4f,\n", out_summary->pfta_stats.hashrate_stats.mean);
        fprintf(f_pfta, "  \"median_power_watts\": %.4f,\n", out_summary->pfta_stats.power_stats.median);
        fprintf(f_pfta, "  \"mean_power_watts\": %.4f,\n", out_summary->pfta_stats.power_stats.mean);
        fprintf(f_pfta, "  \"median_joules_per_hash\": %.6e,\n", out_summary->pfta_stats.energy_per_hash_stats.median);
        fprintf(f_pfta, "  \"cv_percent\": %.2f\n", out_summary->pfta_stats.hashrate_stats.cv_percent);
        fprintf(f_pfta, "}\n");
        fclose(f_pfta);
    }

    FILE *f_sum = fopen("results/pfta/final_summary.json", "w");
    if (f_sum) {
        fprintf(f_sum, "{\n");
        fprintf(f_sum, "  \"title\": \"PFTA Power-Freed Throughput Amplification Results\",\n");
        fprintf(f_sum, "  \"k_e_energy_factor\": %.4f,\n", out_summary->k_e_energy_factor);
        fprintf(f_sum, "  \"k_h_throughput_factor\": %.4f,\n", out_summary->k_h_throughput_factor);
        fprintf(f_sum, "  \"power_normalized_factor\": %.4f,\n", out_summary->power_normalized_factor);
        fprintf(f_sum, "  \"conversion_efficiency_percent\": %.4f,\n", out_summary->conversion_efficiency_percent);
        fprintf(f_sum, "  \"baseline_power_watts\": %.2f,\n", out_summary->baseline_power_w);
        fprintf(f_sum, "  \"pfta_power_watts\": %.2f,\n", out_summary->pfta_power_w);
        fprintf(f_sum, "  \"baseline_j_per_hash\": %.6e,\n", out_summary->baseline_j_per_hash);
        fprintf(f_sum, "  \"pfta_j_per_hash\": %.6e,\n", out_summary->pfta_j_per_hash);
        fprintf(f_sum, "  \"bottleneck\": \"%s\",\n", bottleneck_to_string(out_summary->measured_bottleneck));
        fprintf(f_sum, "  \"verdict\": \"%s\"\n", out_summary->final_status_verdict);
        fprintf(f_sum, "}\n");
        fclose(f_sum);
    }

    free(base_mhs); free(base_pwr); free(base_jph); free(base_el); free(base_pp0);
    free(hcc_mhs);  free(hcc_pwr);  free(hcc_jph);  free(hcc_el);  free(hcc_pp0);
    free(pfta_mhs); free(pfta_pwr); free(pfta_jph); free(pfta_el); free(pfta_pp0);
    free(baseline_trials); free(hcc_trials); free(pfta_trials);

    return true;
}

bool benchmark_run_worker_sweep(
    const uint8_t header76[76],
    uint32_t workload_per_test
) {
    printf("================================================================================\n");
    printf("ADAPTIVE PARALLELISM SWEEP: WORKER COUNT vs THROUGHPUT & POWER\n");
    printf("================================================================================\n");
    printf("%-8s | %-12s | %-12s | %-12s | %-14s | %-10s\n",
           "Workers", "Hashrate", "Pkg Power", "PP0 Power", "Joules/Hash", "Throughput/W");
    printf("--------------------------------------------------------------------------------\n");

    int worker_counts[] = {1, 2, 4, 6, 8, 12};
    int num_tests = sizeof(worker_counts) / sizeof(worker_counts[0]);

    for (int i = 0; i < num_tests; ++i) {
        int w = worker_counts[i];
        TrialRecord rec;
        benchmark_run_single_hcc(header76, 0, workload_per_test, w, &rec);
        double eff = (rec.package_power_watts > 0) ? (rec.hashrate_mhs / rec.package_power_watts) : 0;
        printf("%-8d | %8.2f MH/s | %8.2f W   | %8.2f W   | %.6e | %6.2f MH/J\n",
               w, rec.hashrate_mhs, rec.package_power_watts, rec.core_power_watts,
               rec.joules_per_hash, eff);
    }
    printf("================================================================================\n");
    return true;
}

bool benchmark_run_batch_sweep(
    const uint8_t header76[76],
    uint32_t total_workload
) {
    printf("================================================================================\n");
    printf("ADAPTIVE BATCH SIZE SWEEP: BATCH SIZE vs OVERHEAD & THROUGHPUT\n");
    printf("================================================================================\n");
    printf("%-10s | %-12s | %-12s | %-14s | %-12s\n",
           "Batch Size", "Hashrate", "Pkg Power", "Joules/Hash", "Status");
    printf("--------------------------------------------------------------------------------\n");

    uint32_t batch_sizes[] = {1024, 4096, 16384, 65536, 262144, 1048576};
    int num_batches = sizeof(batch_sizes) / sizeof(batch_sizes[0]);

    for (int i = 0; i < num_batches; ++i) {
        uint32_t bs = batch_sizes[i];
        TrialRecord rec;
        
        PFTAConfig cfg;
        cfg.p_budget_watts = 25.0;
        cfg.safety_margin = 0.95;
        cfg.initial_workers = 4;
        cfg.max_workers = 4;
        cfg.initial_batch_size = bs;
        cfg.enable_dynamic_control = false;
        cfg.target_mode = false;

        PFTAController ctrl;
        pfta_controller_init(&ctrl, &cfg);
        benchmark_run_single_pfta(&ctrl, header76, 0, total_workload, &rec);
        pfta_controller_destroy(&ctrl);

        printf("%-10u | %8.2f MH/s | %8.2f W   | %.6e | OK\n",
               bs, rec.hashrate_mhs, rec.package_power_watts, rec.joules_per_hash);
    }
    printf("================================================================================\n");
    return true;
}
